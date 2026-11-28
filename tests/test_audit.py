from datetime import timedelta, datetime, time
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from django.urls import reverse

from events.models import User, Category, Event, Ticket, Reservation, Payment
from events.views.reservation_cancellation import cancellation_deadline


class AuditRegressionTests(TestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(username='org', email='org@audit.test', role='organizer', password='Passphrase!123')
        self.participant = User.objects.create_user(username='part', email='part@audit.test', role='participant', password='Passphrase!123')
        self.other = User.objects.create_user(username='other', email='other@audit.test', role='participant')
        category = Category.objects.create(name='Audit')
        self.event = Event.objects.create(name='Audit Event', organizer=self.organizer, category=category, date=timezone.localdate()+timedelta(days=10), start_time=time(14), location='Antananarivo', status='published')
        self.ticket = Ticket.objects.create(event=self.event, category='standard', number=1, price=Decimal('100000'), quantity=10, quantity_sold=2)
        self.reservation = Reservation.objects.create(ticket=self.ticket, user=self.participant, quantity=2, amount=Decimal('200000'), status='confirmed')
        Payment.objects.create(reservation=self.reservation, amount=Decimal('200000'), transaction_id='AUDIT-1', screenshot='screenshots/test.png', status='confirmed')

    def cancel(self):
        return self.client.post(reverse('events:participant_reservation_cancel', args=[self.reservation.pk]), {'accept_cancellation':'yes'})

    def test_cancel_refund_and_no_double_stock(self):
        self.client.force_login(self.participant)
        self.assertEqual(self.cancel().status_code,302)
        self.reservation.refresh_from_db(); self.ticket.refresh_from_db()
        self.assertEqual(self.reservation.refund_amount, Decimal('100000'))
        self.assertEqual(self.reservation.refund_status,'pending')
        self.assertEqual(self.ticket.quantity_sold,0)
        self.cancel(); self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.quantity_sold,0)

    def test_foreign_reservation_denied(self):
        self.client.force_login(self.other)
        self.assertEqual(self.cancel().status_code,404)

    def test_j5_boundary(self):
        self.client.force_login(self.participant)
        # La limite exacte est autorisée.
        instant = timezone.now()
        with patch('events.views.reservation_cancellation.cancellation_deadline', return_value=instant), patch('events.views.reservation_cancellation.timezone.now', return_value=instant):
            self.cancel()
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.status,'cancelled')

    def test_after_j5_denied(self):
        self.client.force_login(self.participant)
        instant = timezone.now()
        with patch('events.views.reservation_cancellation.cancellation_deadline', return_value=instant-timedelta(seconds=1)), patch('events.views.reservation_cancellation.timezone.now', return_value=instant):
            self.cancel()
        self.reservation.refresh_from_db();self.ticket.refresh_from_db()
        self.assertEqual(self.reservation.status,'confirmed')
        self.assertEqual(self.ticket.quantity_sold,2)

    def test_refund_completion_is_idempotent(self):
        self.client.force_login(self.participant);self.cancel()
        self.client.force_login(self.organizer)
        url=reverse('events:organizer_refund_complete',args=[self.reservation.pk])
        self.client.post(url,{'refund_reference':'FIRST'})
        self.client.post(url,{'refund_reference':'SECOND'})
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.refund_status,'completed')
        self.assertEqual(self.reservation.refund_reference,'FIRST')

    def test_cancelled_qr_denied(self):
        self.client.force_login(self.participant);self.cancel()
        self.assertEqual(self.client.get(reverse('events:electronic_ticket_qr',args=[self.reservation.pk])).status_code,403)

    def test_invalid_category_does_not_crash(self):
        self.assertEqual(self.client.get(reverse('events:list_events'),{'category':'bad'}).status_code,200)

    def test_inscription_rejects_weak_password(self):
        self.client.post(reverse('events:register'),{'email':'weak@audit.test','password':'123','password_confirm':'123'})
        self.assertFalse(User.objects.filter(email='weak@audit.test').exists())

    def test_idle_status_does_not_renew_and_unlock_password(self):
        import time as clock
        self.client.force_login(self.participant)
        session=self.client.session;session['last_activity']=clock.time()-1000;session.save()
        result=self.client.get(reverse('events:idle_status'))
        self.assertTrue(result.json()['locked'])
        self.assertRedirects(self.client.get(reverse('events:home')),reverse('events:idle_unlock'),fetch_redirect_response=False)
        self.client.post(reverse('events:idle_unlock'),{'password':'WRONG'})
        self.assertTrue(self.client.session['idle_locked'])
        self.client.post(reverse('events:idle_unlock'),{'password':'Passphrase!123'})
        self.assertFalse(self.client.session['idle_locked'])

    def test_public_pages_render(self):
        for name in ['home', 'list_events', 'about', 'features', 'contact', 'login', 'register']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse('events:'+name)).status_code,200)

    def test_organizer_pages_render(self):
        self.client.force_login(self.organizer)
        for name in ['organizer_dashboard','organizer_events','organizer_tickets','organizer_reservations','organizer_participants','organizer_revenues','organizer_reviews','organizer_comments','organizer_subscription','organizer_ticket_create']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse('events:'+name)).status_code,200)

    def test_participant_pages_render(self):
        self.client.force_login(self.participant)
        for name in ['my_reservations','my_favorites','organizer_request_create','notifications']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse('events:'+name)).status_code,200)
        self.assertEqual(self.client.get(reverse('events:electronic_ticket',args=[self.reservation.pk])).status_code,200)
