from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()

class GoogleLoginSerializer(serializers.Serializer):
    """
    用於處理 Google OAuth 認證請求的序列化器。
    """
    token = serializers.CharField(
        required=True, 
        help_text="Google 簽發的 ID Token 或 Access Token"
    )
    token_type = serializers.ChoiceField(
        choices=[('id_token', 'ID Token'), ('access_token', 'Access Token')],
        default='id_token',
        help_text="傳入 Token 的類型"
    )


class UserProfileSerializer(serializers.ModelSerializer):
    """
    用於處理已登入用戶的個人資料查詢與更新。
    """
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'avatar', 'date_joined')
        read_only_fields = ('id', 'email', 'date_joined')
