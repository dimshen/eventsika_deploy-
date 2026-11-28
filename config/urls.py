from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from events.views.payments import payment_media_proof

urlpatterns = [
    path("admin/", admin.site.urls),

    # URLs de l'application EventSika
    path("", include("events.urls")),
]

# Fichiers média en développement
if settings.DEBUG:
    urlpatterns += [path("media/screenshots/<path:filename>", payment_media_proof)]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)