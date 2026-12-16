from datetime import date
from rest_framework import serializers

from timeoff.models import RequestType, TimeOffRequest
from people.models import Employee
from people.serializers import EmployeeSerializer


class TimeOffRequestSerializerBase(serializers.HyperlinkedModelSerializer):
    employee_pk = serializers.IntegerField(source='employee.pk')
    employee_name = serializers.CharField(source='employee.name')
    manager_pk = serializers.IntegerField(source='employee.manager.pk')
    conflicts = serializers.ListField(required=False)
    past = serializers.SerializerMethodField()
    type_pk = serializers.IntegerField(source='type.pk', required=False)
    type_name = serializers.CharField(source='type.name', required=False)
 
    class Meta:
        model = TimeOffRequest
        fields = [
            'url', 'pk', 'employee_pk', 'employee_name', 'manager_pk',
            'start_date', 'end_date', 'start_time', 'end_time', 'past',
            'type_pk', 'type_name', 'note', 'approved', 'created_at',
            'approved_at', 'conflicts'
        ]

    @staticmethod
    def get_past(tor):
        # Return true if the request is in the past
        ed = tor.end_date
        if type(ed) == str:
            ed = date.fromisoformat(ed)
        return ed < date.today()


class TimeOffRequestPublicSerializer(TimeOffRequestSerializerBase):
    pass


class TimeOffRequestPrivateSerializer(TimeOffRequestSerializerBase):
    # Same as base but add private_note
    class Meta:
        model = TimeOffRequest
        fields = [
            'url', 'pk', 'employee_pk', 'employee_name', 'manager_pk',
            'start_date', 'end_date', 'start_time', 'end_time', 'past',
            'type_pk', 'type_name', 'note', 'private_note', 'approved',
            'created_at', 'approved_at', 'conflicts'
        ]


class RequestTypeSerializer(serializers.HyperlinkedModelSerializer):

    organization = serializers.CharField(source='organization.name')
    
    class Meta:
        model = RequestType
        fields = ['pk', 'name', 'organization'] 


class ConflictingResponsibilitiesSerializer(EmployeeSerializer):
    responsibility_names = serializers.ListField()

    class Meta:
        model = Employee
        fields = [
            'pk', 'name', 'responsibility_names'
        ]