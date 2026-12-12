from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('', include('apps.landing.urls')),                       # /
    path('admin/', admin.site.urls),                              # /admin/
    path('auth/', include(('apps.authentication.urls', 'authentication'), namespace='authentication')),
    path('catalogo/', include('apps.inventory.urls', namespace='inventory')),
    path('reservas/', include('apps.bookings.urls', namespace='bookings')),
    # path('gestion/', include('apps.gestion.urls', namespace='gestion')),   # en pausa
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
