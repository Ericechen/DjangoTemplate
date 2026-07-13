from django.shortcuts import redirect
from django.urls import resolve
from django.conf import settings
from django.core.exceptions import PermissionDenied

class AdminAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info.startswith('/admin/'):
            if not request.path_info.startswith('/admin/login/'):
                if not request.user.is_authenticated:
                    from django.contrib.auth.views import redirect_to_login
                    return redirect_to_login(request.get_full_path())
                elif not request.user.is_staff and not getattr(request.user, 'is_admin_staff', False):
                    raise PermissionDenied
        return self.get_response(request)


class FirstLoginMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # 針對具有後台權限的使用者，不需要強制重設密碼
            if getattr(request.user, 'is_staff', False) or getattr(request.user, 'is_admin_staff', False):
                return self.get_response(request)

            # Check if user needs first-time login password change
            if getattr(request.user, 'is_first_login', False):
                try:
                    resolved = resolve(request.path_info)
                    current_url_name = resolved.url_name
                    namespace = resolved.namespace
                    full_url_name = f"{namespace}:{current_url_name}" if namespace else current_url_name
                except Exception:
                    current_url_name = None
                    full_url_name = None

                # List of allowed URL names
                allowed_url_names = [
                    'account_change_password',
                    'account_logout',
                    'account_reset_password',
                ]
                
                # Check if path or url is allowed
                is_allowed = (
                    current_url_name in allowed_url_names or
                    full_url_name in allowed_url_names or
                    request.path_info.startswith('/admin/') or
                    request.path_info.startswith('/health/') or
                    request.path_info.startswith(settings.STATIC_URL) or
                    (settings.MEDIA_URL and request.path_info.startswith(settings.MEDIA_URL))
                )

                if not is_allowed:
                    return redirect('account_change_password')

        return self.get_response(request)

