from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase

from ..views import clear_sent_messages, run_mail_job


class MailQueueViewSecurityTests(TestCase):
    def test_views_require_staff_and_post(self):
        rf = RequestFactory()
        anon_req = rf.post('/mailqueue/')
        anon_req.user = AnonymousUser()
        self.assertEqual(run_mail_job(anon_req).status_code, 302)
        self.assertEqual(clear_sent_messages(anon_req).status_code, 302)

        staff = get_user_model().objects.create_superuser(username='admin', email='a@b.com', password='secret')
        get_req = rf.get('/mailqueue/')
        get_req.user = staff
        self.assertEqual(run_mail_job(get_req).status_code, 405)
        self.assertEqual(clear_sent_messages(get_req).status_code, 405)

        post_req = rf.post('/mailqueue/')
        post_req.user = staff
        self.assertEqual(run_mail_job(post_req).status_code, 200)
        self.assertEqual(clear_sent_messages(post_req).status_code, 200)
