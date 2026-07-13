from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
import uuid

class CustomUser(AbstractUser):
    email = models.EmailField(unique=True, verbose_name="帳號 (Email，登入憑證)")
    full_name = models.CharField(max_length=150, blank=True, verbose_name="真實姓名")
    job_title = models.CharField(max_length=100, blank=True, verbose_name="職稱")
    phone = models.CharField(max_length=50, blank=True, verbose_name="聯繫方式 (電話/手機)")
    is_admin_staff = models.BooleanField(default=False, verbose_name="是否為管理員")
    is_first_login = models.BooleanField(default=True, verbose_name="是否為首次登入")
    
    avatar = models.ImageField(
        upload_to='avatars/', 
        verbose_name="頭像", 
        blank=True, 
        null=True
    )

    class Meta:
        verbose_name = "使用者帳戶"
        verbose_name_plural = "使用者帳戶"

    def save(self, *args, **kwargs):
        if self.is_admin_staff:
            self.is_staff = True
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email or self.username


class PasswordResetCode(models.Model):
    user = models.ForeignKey(
        'CustomUser', 
        on_delete=models.CASCADE, 
        related_name='password_reset_codes',
        verbose_name="關聯使用者"
    )
    code = models.CharField(max_length=6, verbose_name="6碼驗證碼")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    expires_at = models.DateTimeField(verbose_name="過期時間")
    is_used = models.BooleanField(default=False, verbose_name="是否已使用")
    attempts = models.IntegerField(default=0, verbose_name="嘗試次數")
    token = models.CharField(max_length=100, unique=True, null=True, blank=True, verbose_name="一次性驗證Token")

    class Meta:
        verbose_name = "密碼重設驗證碼"
        verbose_name_plural = "密碼重設驗證碼"

    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at and self.attempts < 5

    def __str__(self):
        return f"{self.user.email} - {self.code}"