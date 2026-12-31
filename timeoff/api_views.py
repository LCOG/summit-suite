from asgiref.sync import async_to_sync
import datetime
from time import time
import traceback

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from django.db.models import Q

from mainsite.ms_graph import get_graph_client
from mainsite.helpers import is_true_string, record_error
from people.models import Employee
from responsibilities.models import Responsibility
from timeoff.helpers import (
    add_event_to_outlook, delete_event_from_outlook,
    send_employee_manager_approved_timeoff_request_notification,
    send_manager_new_timeoff_request_notification, update_event_in_outlook
)
from timeoff.models import (
    RequestType, TimeOffRequest, TimeOffRequestTemporaryApprover
)
from timeoff.serializers import (
    ConflictingResponsibilitiesSerializer, RequestTypeSerializer,
    TimeOffRequestPrivateSerializer, TimeOffRequestPublicSerializer
)


class CalendarViewSet(viewsets.ViewSet):
    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            if user.is_superuser:
                return TimeOffRequest.objects.all()
            else:
                return TimeOffRequest.objects.filter(
                    employee__organization=user.employee.organization
                )
        else:
            return TimeOffRequest.objects.none()
    
    def list(self, request):
        queryset = self.get_queryset()
        start = request.GET.get('start', None)
        end = request.GET.get('end', None)
        unit_pk = request.GET.get('unit', None)
        manager_pk = request.GET.get('manager', None)
        title_pk = request.GET.get('title', None)
        calendar = {'timeoff': []}
        if start and end:
            if unit_pk and unit_pk != '-1':
                queryset = queryset.filter(
                    employee__unit_or_program__pk=unit_pk
                )
            if manager_pk and manager_pk != '-1':
                queryset = queryset.filter(employee__manager__pk=manager_pk)
            if title_pk and title_pk != '-1':
                queryset = queryset.filter(employee__job_title__pk=title_pk)
            timeoff = queryset.filter(
                start_date__gte=start, end_date__lte=end
            )
        else:
            timeoff = queryset
        tor_serializer = TimeOffRequestPublicSerializer(
            timeoff, many=True, context={'request': request}
        )
        calendar['timeoff'] = tor_serializer.data
        return Response(calendar)


class TimeOffRequestViewSet(viewsets.ModelViewSet):
    queryset = TimeOffRequest.objects.all()

    def get_serializer_class(self):
        if 'team' in self.request.GET and is_true_string(self.request.GET['team']):
            return TimeOffRequestPublicSerializer
        else:
            return TimeOffRequestPrivateSerializer

    def get_queryset(self):
        """
        This view should return a list of all time off requests for which
        the currently authenticated user is the manager.
        """
        user = self.request.user
        if user.is_authenticated:
            if user.is_superuser:
                return super().get_queryset()
            elif 'managed' in self.request.GET and is_true_string(self.request.GET['managed']):
                requests = TimeOffRequest.objects.filter(
                    employee__manager=user.employee,
                    # Only get requests that are less than 30 days old
                    end_date__gte=\
                        datetime.date.today() - datetime.timedelta(days=60)
                )
                # If this user is a temporary approver for someone else,
                # also show their requests.
                temporary_approvers = TimeOffRequestTemporaryApprover.objects\
                    .filter(
                        employee_in_stead=user.employee,
                        start_date__lte=datetime.date.today(),
                        end_date__gte=datetime.date.today()
                    )
                for approver in temporary_approvers:
                    employee_on_leave = approver.employee_on_leave
                    employee_requests = TimeOffRequest.objects.filter(
                        employee__manager=employee_on_leave,
                        # Only get requests that are less than 30 days old
                        end_date__gte=\
                            datetime.date.today() - datetime.timedelta(days=60)
                    )
                    requests = requests | employee_requests
            elif 'team' in self.request.GET and is_true_string(self.request.GET['team']):
                # Show requests from everyone including and under your
                # program manager
                program_manager = user.employee.get_program_manager
                program_manager_and_descendants = program_manager\
                    .get_descendants_of_employee(program_manager)
                start = self.request.GET.get('start', None)
                end = self.request.GET.get('end', None)
                if start and end:
                    requests = TimeOffRequest.objects.filter(
                        start_date__gte=start, end_date__lte=end,
                        employee__in=program_manager_and_descendants
                    )
                else:
                    requests = TimeOffRequest.objects.filter(
                        employee__in=program_manager_and_descendants
                    )
            else:
                requests = TimeOffRequest.objects.filter(
                    employee=user.employee
                )
            for request in requests:
                request.conflicts = [
                    {
                        'pk': e.pk,
                        'name': e.name,
                        'responsibility_names': e.responsibility_names
                    } for e in request.conflicting_responsibilities
                ]
            return requests
        else:
            return TimeOffRequest.objects.none()

    def create(self, request):
        if 'from' in request.data['dates']:
            start_date = request.data['dates']['from'].replace('/', '-')
            end_date = request.data['dates']['to'].replace('/', '-')
        else:
            start_date = request.data['dates'].replace('/', '-')
            end_date = request.data['dates'].replace('/', '-')
        start_time = request.data.get('startTime', None)
        end_time = request.data.get('endTime', None)
        type = request.data.get('type', None)
        # Prefetch request type so that we can use it in add_request_to_outlook
        type_obj = RequestType.objects.get(pk=type['pk'])\
            if type is not None else None
        note = request.data['note']
        private_note = request.data['privateNote']
        employee = request.user.employee
        tor = TimeOffRequest.objects.create(
            start_date=start_date, end_date=end_date, type=type_obj,
            note=note, private_note=private_note, start_time=start_time,
            end_time=end_time, employee=employee
        )
        send_manager_new_timeoff_request_notification(tor)

        # Add to calendar
        graph_token = request.headers.get("X-Microsoft-Graph-Token")
        expires_on = request.headers.get("X-Microsoft-Graph-Expires-On")
        if graph_token and expires_on:
            graph_client = get_graph_client(graph_token, int(expires_on))
            event = async_to_sync(add_event_to_outlook)(graph_client, tor)
            if event.id is not None:
                tor.outlook_event_id = event.id
                tor.save()

        serialized_tor = TimeOffRequestPrivateSerializer(
            tor, context={'request': request})
        return Response(serialized_tor.data)

    def update(self, request, pk=None):
        tor = TimeOffRequest.objects.get(pk=pk)
        if 'from' in request.data['dates']:
            start_date = request.data['dates']['from'].replace('/', '-')
            end_date = request.data['dates']['to'].replace('/', '-')
        else:
            start_date = request.data['dates'].replace('/', '-')
            end_date = request.data['dates'].replace('/', '-')
        tor.start_time = request.data.get('startTime', None)
        tor.end_time = request.data.get('endTime', None)
        type = request.data.get('type', None)
        # Prefetch request type so that we can use it in add_request_to_outlook
        type_obj = RequestType.objects.get(pk=type['pk'])\
            if type is not None else None
        tor.type = type_obj
        tor.note = request.data['note']
        tor.private_note = request.data['privateNote']
        if start_date != str(tor.start_date) or end_date != str(tor.end_date):
            tor.start_date = start_date
            tor.end_date = end_date
            # Reset approved status since we are making a change
            tor.approved = None
        tor.save()

        # Update calendar event in Outlook if applicable
        graph_token = request.headers.get("X-Microsoft-Graph-Token")
        expires_on = request.headers.get("X-Microsoft-Graph-Expires-On")
        if tor.outlook_event_id and graph_token and expires_on:
            graph_client = get_graph_client(graph_token, int(expires_on))
            async_to_sync(update_event_in_outlook)(graph_client, tor)
        serialized_tor = TimeOffRequestPrivateSerializer(tor,
            context={'request': request})
        return Response(serialized_tor.data)
    
    def partial_update(self, request, pk=None):
        """
        Approve a time off request.
        """
        tor = TimeOffRequest.objects.get(pk=pk)
        tor.approved = request.data['approved']
        tor.save()
        send_employee_manager_approved_timeoff_request_notification(
            tor, request.user.employee)
        serialized_tor = TimeOffRequestPrivateSerializer(tor,
            context={'request': request})
        return Response(serialized_tor.data)

    def destroy(self, request, pk=None):
        # If self.outlook_event_id is set, we should also delete the event from Outlook
        try:
            tor = self.get_object()
            graph_token = request.headers.get("X-Microsoft-Graph-Token")
            expires_on = request.headers.get("X-Microsoft-Graph-Expires-On")
            if tor.outlook_event_id and graph_token and expires_on:
                graph_client = get_graph_client(graph_token, int(expires_on))
                async_to_sync(delete_event_from_outlook)(
                    graph_client, tor.outlook_event_id
                )
            return super().destroy(request, pk)
        except Exception as e:
            message = 'Error deleting TimeOffRequest instance.'
            record_error(message, e, request, traceback.format_exc())
            return Response(
                data=message,
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    # TODO: Duplicated in TimeOffRequest model property
    # TODO: .conflicting_responsibilities. Use a generic helper function to
    # TODO: handle both?
    # A list of employees with time off requests in the same time period with
    # shared/backup responsibilities.
    @action(detail=False, methods=['post'])
    def conflicting_responsibilities(self, request):
        dates = request.data['dates']
        if 'from' in dates:
            start_year, start_month, start_day = dates['from'].split('/')
            end_year, end_month, end_day = dates['to'].split('/')
        else:
            start_year, start_month, start_day = dates.split('/')
            end_year, end_month, end_day = start_year, start_month, start_day
        if 'user' in request.data:
            employee = request.data['user'].employee
        else:
            employee = request.user.employee
        
        # Get all the employees that share a responsibility with this employee
        responsibility_buddies = Employee.objects.filter(
            Q(primary_responsibilities__in=employee.secondary_responsibilities.all()) |
            Q(secondary_responsibilities__in=employee.primary_responsibilities.all())
        ).distinct()

        # Get all the time off requests for those employees that conflict with
        # this request.
        conflicting_tors = TimeOffRequest.objects\
            .filter(employee__in=responsibility_buddies)\
            .exclude(employee=employee)\
            .exclude(
                start_date__gt=datetime.date(int(end_year),
                int(end_month),
                int(end_day))
            )\
            .exclude(
                end_date__lt=datetime.date(int(start_year),
                int(start_month),
                int(start_day))
            )

        # Prune the buddy list of any employees that don't have any conflicting
        # time off requests, and then annotate them with the list of shared
        # responsibilities.
        # First pass: Remove any responsibility buddies that don't have
        # conflicting time off requests.
        for buddy in responsibility_buddies:
            remove_buddy = True
            for tor in conflicting_tors:
                if tor.employee == buddy:
                    remove_buddy = False
            if remove_buddy:
                responsibility_buddies = responsibility_buddies\
                    .exclude(pk=buddy.pk)
        # Second pass: Add the responsibility names to the serialized
        # employees.
        for buddy in responsibility_buddies:
            for tor in conflicting_tors:
                if tor.employee == buddy:
                    conflicting_responsibilities = Responsibility.objects.filter(
                        (Q(primary_employee=employee) & Q(secondary_employee=buddy)) |
                        (Q(secondary_employee=employee) & Q(primary_employee=buddy))
                    )
                    buddy.responsibility_names = [
                        r.name for r in conflicting_responsibilities
                    ]

        serializer = ConflictingResponsibilitiesSerializer(
            responsibility_buddies, many=True, context={'request': request}
        )
        return Response(serializer.data)


class RequestTypeViewSet(viewsets.ModelViewSet):
    queryset = RequestType.objects.all()
    serializer_class = RequestTypeSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            if user.is_superuser:
                return super().get_queryset()
            else:
                return RequestType.objects.filter(
                    organization=user.employee.organization
                )
        else:
            return RequestType.objects.none()