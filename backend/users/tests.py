from unittest.mock import patch
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import TestCase
from django.core import mail
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from allauth.socialaccount.models import SocialAccount
from rest_framework_simplejwt.tokens import RefreshToken
from users.models import PasswordResetCode
from users.forms import CustomUserCreationForm
User = get_user_model()

class CustomUserTests(APITestCase):
    """
    測試自訂 CustomUser 模型的建立與欄位儲存。
    """
    def test_create_user_success(self):
        user = User.objects.create_user(
            username='testuser',
            email='testuser@example.com',
            password='testpassword123'
        )
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'testuser@example.com')
        self.assertFalse(user.is_staff)

    def test_create_superuser(self):
        admin_user = User.objects.create_superuser(
            username='adminuser',
            email='admin@example.com',
            password='adminpassword123'
        )
        self.assertEqual(admin_user.username, 'adminuser')
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)


class GoogleLoginAPITests(APITestCase):
    """
    測試 Google OAuth 登入 API。
    """
    def setUp(self):
        self.login_url = reverse('api_google_login')

    def test_google_login_new_user(self):
        # 測試新使用者使用 Google 登入
        data = {
            "token": "mock_google_token_123",
            "token_type": "id_token"
        }
        response = self.client.post(self.login_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['email'], 'mockuser@example.com')
        
        # 驗證資料庫是否已建立 CustomUser 與 SocialAccount
        user = User.objects.get(email='mockuser@example.com')
        self.assertFalse(user.has_usable_password()) # 密碼應不可用
        
        social_exists = SocialAccount.objects.filter(user=user, provider='google', uid='google-mock-id-12345').exists()
        self.assertTrue(social_exists)

    def test_google_login_existing_email_bind(self):
        # 建立一個同 email 但未綁定 Google 的本地使用者
        existing_user = User.objects.create_user(
            username='existing_local',
            email='mockuser@example.com'
        )
        
        data = {
            "token": "mock_google_token_123",
            "token_type": "id_token"
        }
        response = self.client.post(self.login_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 驗證是否自動與現有帳戶綁定，而不是新建帳戶
        user_count = User.objects.filter(email='mockuser@example.com').count()
        self.assertEqual(user_count, 1)
        
        user = User.objects.get(email='mockuser@example.com')
        self.assertEqual(user.username, 'existing_local')
        
        social_exists = SocialAccount.objects.filter(user=user, provider='google', uid='google-mock-id-12345').exists()
        self.assertTrue(social_exists)

    def test_google_login_existing_bind_success(self):
        # 建立已綁定之使用者
        user = User.objects.create_user(
            username='bound_user',
            email='bound@example.com'
        )
        SocialAccount.objects.create(
            user=user,
            provider='google',
            uid='google-bound-id-555'
        )
        
        # 使用 mock 網路請求測試
        data = {
            "token": "real_google_token_xyz",
            "token_type": "access_token"
        }
        
        # Mock requests.get
        with patch('requests.get') as mock_get:
            mock_response = mock_get.return_value
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "sub": "google-bound-id-555",
                "email": "bound@example.com",
                "name": "Bound User"
            }
            
            response = self.client.post(self.login_url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertIn('access', response.data)
            self.assertEqual(response.data['user']['username'], 'bound_user')

    def test_google_login_invalid_token(self):
        # 測試無效 token
        data = {
            "token": "invalid_token_999",
            "token_type": "id_token"
        }
        
        with patch('requests.get') as mock_get:
            mock_response = mock_get.return_value
            mock_response.status_code = 400
            mock_response.text = "Bad Request"
            
            response = self.client.post(self.login_url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn('error', response.data)


class UserProfileAPITests(APITestCase):
    """
    測試個人資料查詢與更新 API。
    """
    def setUp(self):
        self.user = User.objects.create_user(
            username='profile_user',
            email='profile@example.com'
        )
        self.profile_url = reverse('api_profile')
        
        # 簽發 JWT Token
        refresh = RefreshToken.for_user(self.user)
        self.access_token = str(refresh.access_token)

    def test_get_profile_unauthorized(self):
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_profile_success(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'profile_user')
        self.assertEqual(response.data['email'], 'profile@example.com')

    def test_patch_profile_success(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        data = {
            "username": "new_username"
        }
        response = self.client.patch(self.profile_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'new_username')
        
        # 驗證資料庫
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'new_username')

    def test_patch_profile_email_readonly(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        data = {
            "email": "hacker@example.com" # 試圖修改 email
        }
        response = self.client.patch(self.profile_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 驗證 Email 沒有改變
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'profile@example.com')


class FirstLoginMiddlewareAndAuthTests(APITestCase):
    """
    測試首次登入強制變更密碼中間件與註冊限制。
    """
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.User = get_user_model()
        self.user = self.User.objects.create_user(
            username='auth_user',
            email='auth@example.com',
            password='testpassword123'
        )

    def test_first_login_redirect(self):
        # 預設 is_first_login 為 True
        self.assertTrue(self.user.is_first_login)
        self.client.force_login(self.user)
        
        # 訪問首頁，應被重導向至修改密碼頁面
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('account_change_password'), response.url)

    def test_allowed_urls_not_redirected(self):
        self.client.force_login(self.user)
        
        # 變更密碼頁面不應被重導向
        response = self.client.get(reverse('account_change_password'))
        self.assertEqual(response.status_code, 200)

        # 登出不應被重導向
        response = self.client.get(reverse('account_logout'))
        self.assertEqual(response.status_code, 302) # Allauth logout redirect

    def test_not_first_login_no_redirect(self):
        self.user.is_first_login = False
        self.user.save()
        self.client.force_login(self.user)
        
        # 訪問首頁不應被重導向
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)

    def test_no_signup_adapter(self):
        from users.adapters import NoSignupAccountAdapter
        adapter = NoSignupAccountAdapter()
        self.assertFalse(adapter.is_open_for_signup(None))

    def test_password_change_signal_updates_is_first_login(self):
        # 驗證密碼變更訊號是否會自動更新 is_first_login 為 False
        from allauth.account.signals import password_changed
        self.assertTrue(self.user.is_first_login)
        
        # 發送 password_changed 訊號
        password_changed.send(sender=self.User, request=None, user=self.user)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_first_login)

    def test_admin_access_middleware_blocks_non_staff(self):
        # 普通登入使用者 (is_staff=False, is_admin_staff=False)
        self.client.force_login(self.user)
        response = self.client.get('/admin/')
        # 應被重新導向至首頁，而首頁又會因首次登入機制而跳轉 (302)
        self.assertRedirects(response, '/', target_status_code=302)

    def test_admin_access_middleware_allows_staff(self):
        # 管理員 (is_staff=True)
        self.user.is_staff = True
        self.user.save()
        self.client.force_login(self.user)
        response = self.client.get('/admin/')
        # 不應回傳 403 而是重新導向 (302) 或顯示登入 (如對應到 admin_view)
        self.assertNotEqual(response.status_code, 403)

    def test_admin_access_middleware_allows_admin_staff(self):
        # 業務管理員 (is_admin_staff=True)，自動保存為 is_staff=True
        self.user.is_admin_staff = True
        self.user.save()
        self.assertTrue(self.user.is_staff)
        self.client.force_login(self.user)
        response = self.client.get('/admin/')
        self.assertNotEqual(response.status_code, 403)


class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='resetuser',
            email='reset@example.com',
            password='oldpassword123'
        )

    def test_forgot_password_view_get(self):
        response = self.client.get(reverse('account_reset_password'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'account/password_reset.html')

    def test_forgot_password_view_post_success(self):
        response = self.client.post(reverse('account_reset_password'), {'email': 'reset@example.com'})
        # 驗證是否重導向到驗證碼輸入頁面
        self.assertRedirects(response, f"{reverse('account_verify_code')}?email=reset@example.com")
        
        # 驗證是否建立了驗證碼模型
        reset_code = PasswordResetCode.objects.filter(user=self.user).first()
        self.assertIsNotNone(reset_code)
        self.assertEqual(len(reset_code.code), 6)
        
        # 驗證信件是否發出
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(reset_code.code, mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, ['reset@example.com'])

    def test_forgot_password_view_post_not_exists(self):
        response = self.client.post(reverse('account_reset_password'), {'email': 'notexist@example.com'})
        # 因為輸入的 Email 未註冊，應渲染原頁面並顯示表單錯誤
        self.assertEqual(response.status_code, 200)
        form = response.context['form']
        self.assertIn('email', form.errors)
        self.assertEqual(form.errors['email'][0], '此電子信箱未註冊，請檢查輸入或聯絡管理員。')





    def test_forgot_password_rate_limit(self):
        # 第一次發送
        self.client.post(reverse('account_reset_password'), {'email': 'reset@example.com'})
        # 第二次發送（未滿 60 秒）
        response = self.client.post(reverse('account_reset_password'), {'email': 'reset@example.com'})
        self.assertEqual(response.status_code, 200)
        # 應該有一筆 error 訊息
        messages_list = list(response.context['messages'])
        self.assertEqual(len(messages_list), 1)
        self.assertEqual(str(messages_list[0]), "發送驗證碼過於頻繁，請等待 60 秒後再試。")

    def test_verify_code_view_post_success(self):
        # 建立驗證碼
        code_obj = PasswordResetCode.objects.create(
            user=self.user,
            code='123456',
            expires_at=timezone.now() + timedelta(minutes=10)
        )
        
        # 構造 6 碼輸入 POST 資料
        post_data = {
            'email': 'reset@example.com',
            'code1': '1',
            'code2': '2',
            'code3': '3',
            'code4': '4',
            'code5': '5',
            'code6': '6',
        }
        
        response = self.client.post(reverse('account_verify_code'), post_data)
        code_obj.refresh_from_db()
        
        # 驗證 code_obj 的 token 是否已被建立，且 status 為 is_used = True
        self.assertTrue(code_obj.is_used)
        self.assertIsNotNone(code_obj.token)
        
        # 驗證是否重新導向到重設密碼頁面
        self.assertRedirects(
            response, 
            f"{reverse('account_reset_password_from_key')}?email=reset@example.com&token={code_obj.token}"
        )

    def test_verify_code_view_post_expired(self):
        code_obj = PasswordResetCode.objects.create(
            user=self.user,
            code='123456',
            expires_at=timezone.now() - timedelta(minutes=1) # 已過期
        )
        
        post_data = {
            'email': 'reset@example.com',
            'code1': '1', 'code2': '2', 'code3': '3', 'code4': '4', 'code5': '5', 'code6': '6',
        }
        
        response = self.client.post(reverse('account_verify_code'), post_data)
        code_obj.refresh_from_db()
        self.assertTrue(code_obj.is_used) # 過期的會被標為 used 作廢
        self.assertEqual(response.status_code, 200)

    def test_verify_code_view_post_max_attempts(self):
        code_obj = PasswordResetCode.objects.create(
            user=self.user,
            code='123456',
            expires_at=timezone.now() + timedelta(minutes=10),
            attempts=4 # 已經錯了 4 次，本次若錯即為第 5 次
        )
        
        post_data = {
            'email': 'reset@example.com',
            'code1': '9', 'code2': '9', 'code3': '9', 'code4': '9', 'code5': '9', 'code6': '9',
        }
        
        response = self.client.post(reverse('account_verify_code'), post_data)
        code_obj.refresh_from_db()
        self.assertTrue(code_obj.is_used) # 達到 5 次後被標為 used 作廢
        self.assertEqual(response.status_code, 200)

    def test_reset_password_confirm_success(self):
        # 建立一個已經驗證成功的驗證碼 object（帶有有效 token 且 is_used=True）
        code_obj = PasswordResetCode.objects.create(
            user=self.user,
            code='123456',
            is_used=True,
            token='validtoken123',
            expires_at=timezone.now() + timedelta(minutes=5)
        )
        
        post_data = {
            'email': 'reset@example.com',
            'token': 'validtoken123',
            'new_password': 'newpassword789',
            'confirm_password': 'newpassword789'
        }
        
        response = self.client.post(reverse('account_reset_password_from_key'), post_data)
        
        # 驗證密碼是否更新成功
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newpassword789'))
        
        # 驗證 token 是否作廢
        code_obj.refresh_from_db()
        self.assertIsNone(code_obj.token)
        
        # 驗證是否重新導向至登入頁面
        self.assertRedirects(response, reverse('account_login'))


class CustomUserCreationFormTests(TestCase):
    def test_form_validation_and_save(self):
        data = {
            'email': 'formtest@example.com',
            'username': 'testuser',
            'job_title': '測試工程師',
            'phone': '0912345678',
            'password1': 'securepass123',
            'password2': 'securepass123',
        }
        form = CustomUserCreationForm(data=data)
        self.assertTrue(form.is_valid(), msg=form.errors.as_text())
        user = form.save()
        self.assertEqual(user.email, 'formtest@example.com')
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.job_title, '測試工程師')
        self.assertEqual(user.phone, '0912345678')

    def test_form_duplicate_email(self):
        # 先建立一個同 email 的 user
        User.objects.create_user(
            username='existing_local',
            email='existing@example.com',
            password='password123'
        )
        
        data = {
            'email': 'existing@example.com',
            'username': 'newuser',
            'job_title': '工程師',
            'phone': '0912345678',
            'password1': 'securepass123',
            'password2': 'securepass123',
        }
        form = CustomUserCreationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)




