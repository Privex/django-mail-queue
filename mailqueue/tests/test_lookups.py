from django.test import TestCase

from .. import fields
from ..models import MailerMessage


def make(to_address):
    message = MailerMessage(to_address=to_address, from_address='from@example.com')
    message._save_without_sending()
    return message


class AddressIContainsTestCase(TestCase):
    def setUp(self):
        self.alice = make('Alice@Example.com')
        self.bob = make('bob@example.com')
        self.odd = make('50%_off@example.com')

    def ids(self, value):
        return set(MailerMessage.objects.filter(to_address__icontains=value)
                   .values_list('id', flat=True))

    def test_matches_case_insensitively(self):
        self.assertEqual(self.ids('alice@example'), {self.alice.id})
        self.assertEqual(self.ids('EXAMPLE.COM'), {self.alice.id, self.bob.id, self.odd.id})
        self.assertEqual(self.ids('nobody'), set())

    def test_like_wildcards_are_literal(self):
        self.assertEqual(self.ids('50%_'), {self.odd.id})
        self.assertEqual(self.ids('%'), {self.odd.id})

    def test_too_many_ids_falls_back_to_like(self):
        limit = fields.MAX_PREFETCHED_IDS
        fields.MAX_PREFETCHED_IDS = 1
        try:
            self.assertEqual(self.ids('example'), {self.alice.id, self.bob.id, self.odd.id})
        finally:
            fields.MAX_PREFETCHED_IDS = limit

    def test_update_and_delete(self):
        MailerMessage.objects.filter(to_address__icontains='BOB').update(sent=True)
        self.assertTrue(MailerMessage.objects.get(id=self.bob.id).sent)
        MailerMessage.objects.filter(to_address__icontains='bob').delete()
        self.assertFalse(MailerMessage.objects.filter(id=self.bob.id).exists())
