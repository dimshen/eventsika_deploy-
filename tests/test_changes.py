from datetime import timedelta, time
from decimal import Decimal
from io import BytesIO
import sys,types
from unittest.mock import patch
from django.test import TestCase, RequestFactory
from django.contrib.messages.storage.fallback import FallbackStorage
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template import engines
from django.template.loader import render_to_string
from django.utils import timezone
from django.db import models
from events.models import User, Event, Category, SubscriptionPayment, OrganizerSubscription, OrganizerRequest, EventCreationLog
from events.services.subscriptions import plan_price, subscription_summary, payment_price_is_valid
from events.services.carousel import eligible_carousel_events
from events.organizer_request_forms import OrganizerApplicationForm, application_values
# Garde d'accès identique au module existant, sans écraser celui du projet.
import importlib.util
spec=importlib.util.spec_from_file_location('events.views.admin_organizers','tests/admin_organizers_fixture.py')
mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
from events.views import subscriptions as views
from events.views import organizer_requests as requests_views


def image():
    from PIL import Image
    data=BytesIO();Image.new('RGB',(20,20),'blue').save(data,'PNG')
    return SimpleUploadedFile('piece.png',data.getvalue(),content_type='image/png')


def req(user,data=None,files=None):
    request=RequestFactory().post('/',data={**(data or {}),**(files or {})})
    request.user=user;request.session={};request._messages=FallbackStorage(request)
    return request


class Changes(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username='org',email='org@test.com',password='test',role='organizer')
        self.admin=User.objects.create_user(username='admin',email='admin@test.com',role='admin')
        self.category=Category.objects.create(name='Concerts')

    def payment(self,tier='premium',plan='monthly',amount=None,version=2,user=None):
        return SubscriptionPayment.objects.create(organizer=user or self.user,tier=tier,plan=plan,amount=amount or plan_price(tier,plan),pricing_version=version,payment_method='cash',transaction_id='REF'+str(SubscriptionPayment.objects.count()),proof_data=b'proof',proof_content_type='image/png')

    def active(self,tier='premium',user=None,start=None,end=None):
        payment=self.payment(tier=tier,user=user)
        payment.status='approved';payment.save()
        return OrganizerSubscription.objects.create(organizer=user or self.user,payment=payment,tier=tier,plan='monthly',starts_at=start or timezone.now()-timedelta(days=1),ends_at=end or timezone.now()+timedelta(days=20))

    def event(self,name,user=None,date=None):
        return Event.objects.create(name=name,category=self.category,organizer=user or self.user,location='Antananarivo',date=date or timezone.localdate()+timedelta(days=2),start_time=time(12),status='published')

    def test_six_prices(self):
        for tier,monthly,yearly in [('standard',100000,1000000),('vip',300000,3000000),('premium',550000,6000000)]:
            self.assertEqual(plan_price(tier,'monthly'),Decimal(monthly));self.assertEqual(plan_price(tier,'yearly'),Decimal(yearly))

    def test_free_quota_common_even_after_switch_and_delete(self):
        self.event('A');event=self.event('B');event.delete()
        self.user.organizer_tier='premium';self.user.save()
        with self.assertRaises(ValidationError):self.event('C')
        self.assertEqual(subscription_summary(self.user)['remaining'],0)
        self.assertTrue(all(e.carousel_tier == 'free' for e in eligible_carousel_events()))

    def test_paid_period_and_unlimited(self):
        self.active()
        for i in range(4):self.event('Paid'+str(i))
        with self.assertRaises(ValidationError):self.event('Outside',date=timezone.localdate()+timedelta(days=40))

    def test_carousel_paid_tiers_and_expiry(self):
        self.active('standard');std=self.event('Standard')
        vip=User.objects.create_user(username='vip',email='vip@test.com',role='organizer');self.active('vip',vip);v=self.event('VIP',vip)
        prem=User.objects.create_user(username='prem',email='p@test.com',role='organizer');self.active('premium',prem);p=self.event('Premium',prem)
        result=eligible_carousel_events();self.assertEqual([e.pk for e in result],[p.pk,v.pk,std.pk])
        Event.objects.filter(pk=p.pk).update(status='draft');self.assertNotIn(p.pk,[e.pk for e in eligible_carousel_events()])
        OrganizerSubscription.objects.filter(organizer=vip).update(starts_at=timezone.now()-timedelta(days=10),ends_at=timezone.now()-timedelta(days=1))
        self.assertEqual(next(e.carousel_tier for e in eligible_carousel_events() if e.pk == v.pk), 'free')
        Event.objects.filter(pk=std.pk).update(date=timezone.localdate()-timedelta(days=1));self.assertTrue(all(e.carousel_tier == 'free' for e in eligible_carousel_events()))

    def test_admin_payment_keeps_tier_and_is_idempotent(self):
        p=self.payment('vip')
        response=views.admin_subscription_decide(req(self.admin,{'action':'approve'}),p.pk)
        self.assertEqual(response.status_code,302);self.assertEqual(OrganizerSubscription.objects.get(payment=p).tier,'vip')
        views.admin_subscription_decide(req(self.admin,{'action':'approve'}),p.pk)
        self.assertEqual(OrganizerSubscription.objects.filter(payment=p).count(),1)

    def test_legacy_price_and_invalid_new_price(self):
        old=self.payment('standard','yearly',Decimal(900000),1)
        self.assertTrue(payment_price_is_valid(old));old.pricing_version=2;self.assertFalse(payment_price_is_valid(old))
        old.amount=Decimal(1);self.assertFalse(payment_price_is_valid(old))

    def test_self_approval_and_participant_denied(self):
        p=self.payment()
        with self.assertRaises(PermissionDenied):views.admin_subscription_decide(req(self.user,{'action':'approve'}),p.pk)
        participant=User.objects.create_user(username='part',email='part@test.com')
        with self.assertRaises(PermissionDenied):views.organizer_subscription(req(participant,{'action':'select_free','tier':'premium'}))

    def test_checkout_never_accepts_client_price(self):
        data={'tier':'vip','payment_method':'cash','transaction_id':'CHECKOUT','amount':'1'}
        response=views.subscription_checkout(req(self.user,data,{'screenshot':image()}),'monthly')
        self.assertEqual(response.status_code,302)
        p=SubscriptionPayment.objects.get(transaction_id='CHECKOUT');self.assertEqual(p.amount,Decimal(300000));self.assertEqual(p.tier,'vip')

    def test_invalid_tier_and_invalid_proof(self):
        from django.http import Http404
        with self.assertRaises(Http404):views.subscription_checkout(req(self.user,{'tier':'super'}),'monthly')
        form=OrganizerApplicationForm({'phone':'bad','stat_number':'STAT','nif_number':'NIF','motivation':'Un projet événementiel sérieux.'},{'photo':image(),'stat_photo':image(),'nif_photo':image()})
        self.assertFalse(form.is_valid());self.assertIn('phone',form.errors)

    def valid_form(self,rcs=''):
        return OrganizerApplicationForm({'phone':'032 12 663 14','stat_number':'STAT123','nif_number':'NIF123','rcs_number':rcs,'motivation':'Organisation de concerts et de conférences.'},{'photo':image(),'stat_photo':image(),'nif_photo':image()})

    def test_required_docs_and_rcs_pair(self):
        form=self.valid_form();self.assertTrue(form.is_valid(),form.errors)
        form=self.valid_form('RCS123');self.assertFalse(form.is_valid());self.assertIn('rcs_photo',form.errors)
        form=OrganizerApplicationForm({'phone':'0321266314','stat_number':'STAT','nif_number':'NIF','motivation':'Organisation de spectacles.'})
        self.assertFalse(form.is_valid());self.assertIn('photo',form.errors);self.assertIn('stat_photo',form.errors);self.assertIn('nif_photo',form.errors)

    def test_old_application_cannot_be_approved(self):
        user=User.objects.create_user(username='app',email='app@test.com')
        app=OrganizerRequest.objects.create(user=user,motivation='Ancienne demande')
        requests_views.admin_organizer_request_decide(req(self.admin,{'action':'approve'}),app.pk)
        user.refresh_from_db();self.assertEqual(user.role,'participant')

    def test_complete_application_private_files_and_approval(self):
        user=User.objects.create_user(username='app',email='app@test.com');form=self.valid_form();self.assertTrue(form.is_valid())
        app=OrganizerRequest.objects.create(user=user,**application_values(form))
        other=User.objects.create_user(username='other',email='other@test.com')
        with self.assertRaises(PermissionDenied):requests_views.organizer_request_document(type('R',(),{'user':other,'method':'GET'})(),app.pk,'stat')
        response=requests_views.organizer_request_document(type('R',(),{'user':user,'method':'GET'})(),app.pk,'stat')
        self.assertEqual(response['Cache-Control'],'private, no-store');response.close()
        requests_views.admin_organizer_request_decide(req(self.admin,{'action':'approve'}),app.pk)
        user.refresh_from_db();self.assertEqual(user.role,'organizer');self.assertEqual(user.phone,'032 12 663 14');self.assertFalse(user.is_staff)

    def test_templates_compile(self):
        from pathlib import Path
        engine=engines['django'].engine
        for path in Path('events/templates').rglob('*.html'):engine.from_string(path.read_text())

    def test_free_selection_no_subscription_created(self):
        response=views.organizer_subscription(req(self.user,{'action':'select_free','tier':'premium'}))
        self.assertEqual(response.status_code,302);self.user.refresh_from_db();self.assertEqual(self.user.organizer_tier,'premium')
        self.assertFalse(OrganizerSubscription.objects.exists())

    def test_submission_and_legacy_pending_completion(self):
        user=User.objects.create_user(username='newapp',email='newapp@test.com')
        old=OrganizerRequest.objects.create(user=user,motivation='Ancienne demande de passage organisateur')
        data={'phone':'0321266314','stat_number':'STAT','nif_number':'NIF','motivation':'Je souhaite organiser des conférences.'}
        response=requests_views.organizer_request_create(req(user,data,{'photo':image(),'stat_photo':image(),'nif_photo':image()}))
        self.assertEqual(response.status_code,302);old.refresh_from_db()
        self.assertEqual(old.documents_version,1);self.assertTrue(old.stat_data)
        self.assertEqual(OrganizerRequest.objects.filter(user=user,status='pending').count(),1)

    def test_payment_renewal_waits_for_existing_period(self):
        current=self.active('standard')
        p=self.payment('premium')
        views.admin_subscription_decide(req(self.admin,{'action':'approve'}),p.pk)
        new=OrganizerSubscription.objects.get(payment=p)
        self.assertEqual(new.starts_at,current.ends_at)
        self.assertTrue(all(e.carousel_tier == 'free' for e in eligible_carousel_events()))
