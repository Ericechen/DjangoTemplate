"""
URL configuration for mysite project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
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
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import views
from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from health_check.views import HealthCheckView

from users import views as users_views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 覆寫 django-allauth 的密碼重設流程路由
    path('accounts/password/reset/', users_views.ForgotPasswordView.as_view(), name='account_reset_password'),
    path('accounts/password/verify/', users_views.VerifyCodeView.as_view(), name='account_verify_code'),
    path('accounts/password/reset/confirm/', users_views.ResetPasswordConfirmView.as_view(), name='account_reset_password_from_key'),

    path('accounts/', include('allauth.urls')),
    path('', views.home, name='home'),

    # Swagger API v1 互動文件
    path('api/v1/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/v1/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/v1/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # JWT 驗證 (重新整理 Token)
    path('api/v1/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # 帳號管理 API (註冊 / 個人資料)
    path('api/v1/', include('users.urls')),

    # 系統健康檢查 (Health Check)
    path('health/', HealthCheckView.as_view(), name='health_check'),
]

# 在本地開發模式下，允許瀏覽器存取上傳的 Media 媒體檔案 (例如用戶頭像)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = 'mysite.views.custom_403_handler'
handler404 = 'mysite.views.custom_404_handler'
