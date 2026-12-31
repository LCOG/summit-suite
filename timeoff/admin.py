from django.contrib import admin
from django.forms import ModelForm

from .models import (
    RequestType, TimeOffRequest, TimeOffRequestTemporaryApprover
)


class TimeOffRequestAdminForm(ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if hasattr(self.instance, 'employee'):
            self.fields['type'].queryset = RequestType.objects.filter(
                organization=self.instance.employee.organization
            )


@admin.register(TimeOffRequest)
class TimeOffRequestAdmin(admin.ModelAdmin):
    list_display = ("pk", "employee", "start_date", "end_date", "approved",
        "created_at")
    form = TimeOffRequestAdminForm
    readonly_fields = ("outlook_event_id",)


@admin.register(RequestType)
class RequestTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "organization")
    list_filter = ("organization",)


@admin.register(TimeOffRequestTemporaryApprover)
class TimeOffRequestTemporaryApproverAdmin(admin.ModelAdmin):
    list_display = ("employee_on_leave", "employee_in_stead", "start_date",
        "end_date")
