import logging
import requests
from django.contrib.auth import get_user_model
from allauth.socialaccount.models import SocialAccount
from .constants import GOOGLE_ID_TOKEN_INFO_URL, GOOGLE_ACCESS_TOKEN_INFO_URL, MOCK_GOOGLE_TOKEN

logger = logging.getLogger(__name__)
User = get_user_model()

class GoogleAuthService:
    """
    處理 Google OAuth 認證與本地帳戶綁定建立的核心服務。
    """
    
    @staticmethod
    def verify_token(token: str, token_type: str) -> dict | None:
        """
        向 Google API 驗證 Token 並取得用戶資料。
        """
        if token == MOCK_GOOGLE_TOKEN:
            return {
                "sub": "google-mock-id-12345",
                "email": "mockuser@example.com",
                "name": "Google Mock User",
                "picture": "https://example.com/avatar.jpg"
            }
            
        try:
            if token_type == 'id_token':
                url = f"{GOOGLE_ID_TOKEN_INFO_URL}{token}"
            else:
                url = f"{GOOGLE_ACCESS_TOKEN_INFO_URL}{token}"
                
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Google token validation failed: {response.text}")
        except Exception as e:
            logger.error(f"Google API request failed: {str(e)}")
            
        return None

    @staticmethod
    def get_or_create_user(google_data: dict):
        """
        尋找現有的 SocialAccount、或者透過 Email 進行綁定，
        若皆不存在則建立新的 CustomUser 並與 Google OAuth ID 綁定。
        """
        uid = google_data['sub']
        email = google_data['email']
        
        # 1. 尋找已綁定的 SocialAccount
        social_account = SocialAccount.objects.filter(provider='google', uid=uid).first()
        if social_account:
            return social_account.user
            
        # 2. 檢查是否有同 email 的使用者存在
        user = User.objects.filter(email=email).first()
        if not user:
            # 建立新使用者，確保 username 唯一
            username_base = email.split('@')[0]
            username = username_base
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{username_base}_{counter}"
                counter += 1
                
            user = User.objects.create_user(
                username=username,
                email=email,
            )
            user.set_unusable_password()
            user.save()
            
        # 3. 建立 SocialAccount 綁定
        SocialAccount.objects.create(
            user=user,
            provider='google',
            uid=uid,
            extra_data=google_data
        )
        return user
