from django.urls import path
from .views import GoogleLoginAPIView, UserProfileAPIView

urlpatterns = [
    path('auth/google/', GoogleLoginAPIView.as_view(), name='api_google_login'),
    path('profile/', UserProfileAPIView.as_view(), name='api_profile'),
]
