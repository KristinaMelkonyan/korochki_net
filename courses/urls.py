from django.urls import path
from . import views
from django.views.generic.base import TemplateView  

urlpatterns = [
    path('', views.slider_view, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('applications/', views.applications_view, name='applications'),
    path('create-application/', views.create_application_view, name='create_application'),
    path('reviews/', views.reviews_view, name='reviews'),
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain')),
    path('sitemap.xml', TemplateView.as_view(template_name='sitemap.xml', content_type='application/xml')),
]