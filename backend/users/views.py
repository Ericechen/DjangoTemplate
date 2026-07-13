import logging
import random
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.views import View
from django.contrib import messages
from django.utils import timezone
from django import forms
from django.urls import reverse

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema

from .serializers import GoogleLoginSerializer, UserProfileSerializer
from .services import GoogleAuthService
from .models import PasswordResetCode
from .emails import send_verification_email

logger = logging.getLogger(__name__)
User = get_user_model()


class GoogleLoginAPIView(APIView):
    """
    接收 Google 的 id_token 或 access_token。
    透過 GoogleAuthService 驗證與處理本地帳戶綁定關聯，最後簽發 JWT。
    """
    permission_classes = [AllowAny]

    @extend_schema(
        summary="透過 Google 登入/綁定",
        description="傳入 Google 簽發的 ID Token 或 Access Token。後端驗證後，會尋找或自動建立本地帳戶，並綁定 Google OAuth ID，最後回傳 JWT 認證憑證。",
        request=GoogleLoginSerializer,
        responses={200: dict}
    )
    def post(self, request):
        serializer = GoogleLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        token = serializer.validated_data['token']
        token_type = serializer.validated_data['token_type']

        # 透過服務層驗證 Token 取得 Google 用戶資料
        google_data = GoogleAuthService.verify_token(token, token_type)
        if not google_data:
            return Response(
                {"error": "Google 認證失敗，無效的 Token。"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 透過服務層尋找、建立或綁定用戶
        user = GoogleAuthService.get_or_create_user(google_data)
        
        # 簽發 JWT Token
        refresh = RefreshToken.for_user(user)
        user_serializer = UserProfileSerializer(user)
        
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': user_serializer.data
        }, status=status.HTTP_200_OK)


class UserProfileAPIView(APIView):
    """
    已登入用戶的個人資料查詢與更新端點。
    必須在 Header 中帶入: Authorization: Bearer <your_access_token>
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="取得當前登入使用者的資料",
        description="此端點受到 JWT 認證保護，回傳目前登入者的基本資料。",
        responses={200: UserProfileSerializer}
    )
    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="完整更新當前登入使用者的資料",
        description="此端點受到 JWT 認證保護，可以用於完整更新用戶的個人簡介、頭像或使用者名稱。Email 為唯讀。",
        request=UserProfileSerializer,
        responses={200: UserProfileSerializer}
    )
    def put(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="部分更新當前登入使用者的資料",
        description="此端點受到 JWT 認證保護，可以用於部分更新用戶的個人簡介、頭像或使用者名稱。Email 為唯讀。",
        request=UserProfileSerializer,
        responses={200: UserProfileSerializer}
    )
    def patch(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# =========================================================================
# 密碼重設與發送驗證碼相關功能
# =========================================================================


class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        label="電子信箱",
        widget=forms.EmailInput(attrs={
            'placeholder': 'your-email@example.com',
            'class': 'form-input w-full rounded-full py-3 pl-10 pr-4 text-[15px] placeholder-gray-400 text-[#1d1d1f]'
        })
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        User = get_user_model()
        if not User.objects.filter(email=email).exists():
            raise forms.ValidationError("此電子信箱未註冊，請檢查輸入或聯絡管理員。")
        return email


class ResetPasswordConfirmForm(forms.Form):
    new_password = forms.CharField(
        label="新密碼",
        widget=forms.PasswordInput(attrs={
            'placeholder': '請輸入新密碼',
            'id': 'id_new_password',
            'class': 'form-input w-full rounded-full py-3 pl-10 pr-10 text-[15px] placeholder-gray-400 text-[#1d1d1f]'
        })
    )
    confirm_password = forms.CharField(
        label="確認新密碼",
        widget=forms.PasswordInput(attrs={
            'placeholder': '請再次輸入新密碼',
            'id': 'id_confirm_password',
            'class': 'form-input w-full rounded-full py-3 pl-10 pr-10 text-[15px] placeholder-gray-400 text-[#1d1d1f]'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        if new_password and confirm_password and new_password != confirm_password:
            raise forms.ValidationError("兩次輸入的密碼不相同。")
        
        if new_password and len(new_password) < 6:
            raise forms.ValidationError("密碼長度至少需要 6 個字元。")
            
        return cleaned_data


class ForgotPasswordView(View):
    def get(self, request):
        form = ForgotPasswordForm()
        return render(request, 'account/password_reset.html', {'form': form})

    def post(self, request):
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.get(email=email)

            # 限流：檢查最近一筆發送紀錄是否在 60 秒內
            last_code = PasswordResetCode.objects.filter(user=user).order_by('-created_at').first()
            if last_code and (timezone.now() - last_code.created_at).total_seconds() < 60:
                messages.error(request, "發送驗證碼過於頻繁，請等待 60 秒後再試。")
                return render(request, 'account/password_reset.html', {'form': form})

            # 生成 6 位數驗證碼
            code = f"{random.randint(100000, 999999)}"
            expires_at = timezone.now() + timedelta(minutes=10)

            # 將該用戶先前所有未使用的驗證碼失效
            PasswordResetCode.objects.filter(user=user, is_used=False).update(is_used=True)

            # 儲存新的驗證碼
            PasswordResetCode.objects.create(
                user=user,
                code=code,
                expires_at=expires_at
            )

            # 發送郵件
            send_verification_email(email, code)

            # 重新導向至驗證碼輸入頁面
            return redirect(f"{reverse('account_verify_code')}?email={email}")
        
        return render(request, 'account/password_reset.html', {'form': form})


class VerifyCodeView(View):
    def get(self, request):
        email = request.GET.get('email')
        if not email:
            messages.error(request, "請先輸入您的電子信箱。")
            return redirect('account_reset_password')
        return render(request, 'account/password_reset_verify.html', {'email': email})

    def post(self, request):
        email = request.POST.get('email')
        # 合併 6 個輸入框的驗證碼
        code_parts = [request.POST.get(f'code{i}', '') for i in range(1, 7)]
        code = ''.join(code_parts)

        if not email:
            messages.error(request, "請提供電子信箱。")
            return redirect('account_reset_password')

        user = User.objects.filter(email=email).first()
        if not user:
            messages.error(request, "使用者不存在。")
            return redirect('account_reset_password')

        # 取得最新一筆未使用的驗證碼
        reset_code = PasswordResetCode.objects.filter(user=user, is_used=False).order_by('-created_at').first()

        if not reset_code:
            messages.error(request, "驗證碼無效或已過期，請重新獲取。")
            return render(request, 'account/password_reset_verify.html', {'email': email})

        # 檢查是否過期
        if timezone.now() > reset_code.expires_at:
            reset_code.is_used = True
            reset_code.save()
            messages.error(request, "驗證碼已過期，請重新發送。")
            return render(request, 'account/password_reset_verify.html', {'email': email})

        # 檢查嘗試次數
        if reset_code.attempts >= 5:
            reset_code.is_used = True
            reset_code.save()
            messages.error(request, "驗證碼錯誤嘗試次數過多已失效，請重新發送。")
            return render(request, 'account/password_reset_verify.html', {'email': email})

        # 驗證
        if reset_code.code != code:
            reset_code.attempts += 1
            reset_code.save()
            remaining = 5 - reset_code.attempts
            if remaining <= 0:
                reset_code.is_used = True
                reset_code.save()
                messages.error(request, "驗證碼已失效，請重新發送。")
            else:
                messages.error(request, f"驗證碼錯誤，您還有 {remaining} 次嘗試機會。")
            return render(request, 'account/password_reset_verify.html', {'email': email})

        # 驗證成功
        reset_code.is_used = True
        # 生成一次性 token
        one_time_token = uuid.uuid4().hex
        reset_code.token = one_time_token
        # 設定 token 有效期為 5 分鐘
        reset_code.expires_at = timezone.now() + timedelta(minutes=5)
        reset_code.save()

        return redirect(f"{reverse('account_reset_password_from_key')}?email={email}&token={one_time_token}")


class ResetPasswordConfirmView(View):
    def get_valid_reset_code(self, email, token):
        if not email or not token:
            return None
        return PasswordResetCode.objects.filter(
            user__email=email,
            token=token,
            is_used=True,
            expires_at__gt=timezone.now()
        ).first()

    def get(self, request):
        email = request.GET.get('email')
        token = request.GET.get('token')
        
        reset_code = self.get_valid_reset_code(email, token)
        if not reset_code:
            messages.error(request, "重設密碼連結已失效或過期，請重新申請。")
            return redirect('account_reset_password')
            
        form = ResetPasswordConfirmForm()
        return render(request, 'account/password_reset_from_key.html', {
            'form': form,
            'email': email,
            'token': token
        })

    def post(self, request):
        email = request.POST.get('email')
        token = request.POST.get('token')
        
        reset_code = self.get_valid_reset_code(email, token)
        if not reset_code:
            messages.error(request, "重設密碼連結已失效或過期，請重新申請。")
            return redirect('account_reset_password')
            
        form = ResetPasswordConfirmForm(request.POST)
        if form.is_valid():
            new_password = form.cleaned_data['new_password']
            user = reset_code.user
            user.set_password(new_password)
            user.save()
            
            # 作廢一次性 token
            reset_code.token = None
            reset_code.save()
            
            messages.success(request, "密碼重設成功，請使用新密碼登入。")
            return redirect('account_login')
            
        return render(request, 'account/password_reset_from_key.html', {
            'form': form,
            'email': email,
            'token': token
        })

