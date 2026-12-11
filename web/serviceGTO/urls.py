from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='registration/login.html'
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('accounts/register/', views.register, name='register'),
    path('accounts/profile/', views.profile, name='profile'),
    path('payment/hide-card/<int:player_id>/', views.hide_card_payment,
         name='hide_card_payment'),
    path("cabinet/", views.cabinet_profile, name="cabinet_profile"),
    path("cabinet/login/", views.cabinet_login, name="cabinet_login"),
    path("cabinet/register/", views.cabinet_register, name="cabinet_register"),
    path("cabinet/results/", views.cabinet_results, name="cabinet_results"),
    path("cabinet/progress/", views.cabinet_progress, name="cabinet_progress"),
    path("cabinet/pay/hide/", views.pay_hide_player, name="pay_hide"),
    path("cabinet/logout/", views.cabinet_logout, name="cabinet_logout"),
]