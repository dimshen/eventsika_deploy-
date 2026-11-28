from django.urls import path,include
from django.http import HttpResponse
names = ['home','login','organizer_events','organizer_dashboard','organizer_subscription','admin_subscription_payments','admin_organizer_requests','organizer_request_create','admin_organizers']
patterns = [path(n+'/',lambda request:HttpResponse('ok'),name=n) for n in names]
patterns += [path('checkout/<str:plan>/',lambda r,plan:HttpResponse('ok'),name='subscription_checkout')]
for name in ['subscription_proof','admin_subscription_decide','admin_organizer_request_decide']:
 patterns.append(path(name+'/<int:pk>/',lambda r,pk:HttpResponse('ok'),name=name))
patterns += [path('document/<int:request_id>/<str:kind>/',lambda r,request_id,kind:HttpResponse('ok'),name='organizer_request_document'),path('event/<int:pk>/',lambda r,pk:HttpResponse('ok'),name='detail')]
urlpatterns=[path('',include((patterns,'events'),namespace='events'))]
