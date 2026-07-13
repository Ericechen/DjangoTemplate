from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from unfold.admin import ModelAdmin
from import_export.admin import ImportExportMixin
from .models import CustomUser
from .resources import UserResource

from django.utils.translation import gettext_lazy as _

@admin.register(CustomUser)
class CustomUserAdmin(ImportExportMixin, DjangoUserAdmin, ModelAdmin):
    resource_class = UserResource
    model = CustomUser
    
    # Show fields in the admin list view
    list_display = (
        'username', 'email', 'full_name', 
        'job_title', 'phone', 'is_admin_staff', 'is_first_login', 'is_staff'
    )
    list_display_links = ('username', 'email', 'full_name', 'job_title', 'phone')
    
    # Filter sidebar in the list view
    list_filter = ('is_admin_staff', 'is_first_login', 'is_staff', 'is_superuser')
    
    # Fields to search
    search_fields = ('username', 'email', 'full_name', 'phone')

    # Custom Admin Actions
    actions = ['force_password_reset']

    @admin.action(description="強制要求重設密碼 (下次前台登入)")
    def force_password_reset(self, request, queryset):
        count = queryset.update(is_first_login=True)
        self.message_user(request, f"已成功設定 {count} 名使用者於下次登入時需重設密碼。")

    # Unfold custom list configurations
    list_fullwidth = True
    list_filter_sheet = False  # standard sidebar filter
    list_per_page = 10

    # Fieldsets override: 隱藏欄位但保留功能
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (_("Personal info"), {"fields": ("first_name", "last_name", "email")}),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_superuser",
                ),
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
        ('自訂業務欄位', {
            'fields': ('full_name', 'job_title', 'phone', 'is_admin_staff', 'is_first_login'),
        }),
    )
