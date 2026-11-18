import os
from django.conf import settings
from django.core.files.storage import FileSystemStorage, default_storage
from django.utils.crypto import get_random_string

MAILQUEUE_ATTACHMENT_DIR = getattr(settings, 'MAILQUEUE_ATTACHMENT_DIR', 'mailqueue-attachments')


class MailerStorage(FileSystemStorage):
    def __init__(self, location=None):
        if not location:
            location = settings.MAILQUEUE_ROOT
        FileSystemStorage.__init__(self, location=location)

    def url(self, name):
        # Attachments are kept outside the web root; nothing serves them.
        return ''


def get_storage():
    """Storage for attachments. Passed to the model field as a function, so it must return one."""
    if getattr(settings, 'MAILQUEUE_STORAGE', False):
        return MailerStorage() if hasattr(settings, 'MAILQUEUE_ROOT') \
            else FileSystemStorage(location=settings.MEDIA_ROOT)
    return default_storage


def upload_to(instance, filename):
    # Because filename may also contain path
    # which is unneeded and may be harmful
    filename = filename.split(os.sep)[-1]
    # Because instead of filesystem, email message
    # can have multiple attachments with the same filename
    return '{0}/{1}_{2}'.format(MAILQUEUE_ATTACHMENT_DIR, get_random_string(length=24), filename)
