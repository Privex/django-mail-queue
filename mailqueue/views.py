from django.contrib.auth.decorators import user_passes_test
from django.http import HttpResponse
from django.views.decorators.http import require_POST

from mailqueue.models import MailerMessage

_staff_required = user_passes_test(lambda u: bool(getattr(u, 'is_authenticated', False) and u.is_active and u.is_staff))


@_staff_required
@require_POST
def run_mail_job(request):
    MailerMessage.objects.send_queued()

    response = HttpResponse()
    response.status_code = 200
    return response


@_staff_required
@require_POST
def clear_sent_messages(request):
    MailerMessage.objects.clear_sent_messages()

    response = HttpResponse()
    response.status_code = 200
    return response
