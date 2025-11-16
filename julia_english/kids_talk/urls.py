# urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'kids_talk'

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('register/', views.register, name='register'),
    path('confirm-email/<username>/<token>/', views.confirm_email_with_terms, name='confirm_email_with_terms'),
    path('confirm-temporary-email/<str:username>/<str:token>/', views.confirm_temporary_email, name='confirm_temporary_email'),
    path('terms-and-conditions/', views.terms_and_conditions, name='terms_and_conditions'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='registration/logout.html'), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('chat/<int:topic_id>/', views.chat, name='chat'),
    path('chat/<int:topic_id>/<int:conv_id>/', views.chat, name='chat'),
    path('api/send-message/', views.send_message, name='send_message'),
    path('api/generate-tts/', views.generate_tts, name='generate_tts'),
    path('api/complete-topic/', views.complete_topic, name='complete_topic'),
    path('congratulations/<str:username>/<int:conversation_id>/', views.congratulations, name='congratulations'),
    path('profile/', views.profile, name='profile'),
    path('email-change-confirm/<username>/<token>/', views.email_change_confirm, name='email_change_confirm'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/<username>/<token>/', views.reset_password, name='reset_password'),
    path('update-mode/', views.update_mode, name='update_mode'),
]
