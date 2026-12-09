from datetime import datetime

from django.apps import apps
from django.utils.timezone import get_current_timezone


def end_all_desk_reservations():
    DeskReservation = apps.get_model('deskreservation', 'DeskReservation')
    checked_out_at = datetime.now(tz=get_current_timezone())
    return DeskReservation.objects.filter(
        check_out__isnull=True,
    ).update(
        check_out=checked_out_at,
    )
