import subprocess
import sys
from io import StringIO

from django.core.files.storage import default_storage
from django.core.management import call_command
from django.test import TestCase

from ..models import Attachment
from ..utils import get_storage

CHECK_WITH_STORAGE_ON = """
import django
from django.conf import settings
from django.core.management import call_command

settings.configure(
    DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}},
    INSTALLED_APPS=['django.contrib.auth', 'django.contrib.contenttypes', 'mailqueue'],
    MAILQUEUE_STORAGE=True,
    MEDIA_ROOT=%r,
    USE_TZ=True,
)
django.setup()
call_command('makemigrations', 'mailqueue', check=True, dry_run=True)
"""


class MigrationStateTestCase(TestCase):
    def test_models_match_migrations(self):
        # exits with an error when a migration is missing
        call_command('makemigrations', 'mailqueue', check=True, dry_run=True, stdout=StringIO())

    def test_attachment_storage_is_recorded_as_the_function(self):
        field = Attachment._meta.get_field('file_attachment')
        self.assertIs(field.deconstruct()[3]['storage'], get_storage)
        self.assertIs(field.storage, default_storage)

    def test_models_match_migrations_with_mailqueue_storage_on(self):
        # MAILQUEUE_STORAGE is read when the model is imported, so this needs its own process
        for media_root in ('', '/srv/media'):
            result = subprocess.run(
                [sys.executable, '-c', CHECK_WITH_STORAGE_ON % media_root],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout.decode())
