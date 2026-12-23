"""
URL configuration for django_app project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import include, path, handler404
from django.conf import settings
from django.conf.urls.static import static
from serviceGTO import views
from dkango.views.default import page_not_found
from serviceGTO.admin import custom_admin_site

handler404 = 'django.views.defaults.page_not_found'

urlpatterns = [
    path('admin/', custom_admin_site.urls),
    path('', views.index, name='index'),
    path('results/', views.results, name='results'),
    path('', include('serviceGTO.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)