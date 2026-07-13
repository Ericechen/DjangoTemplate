"""
ASGI config for mysite project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings')

# 預先初始化 Django ASGI 應用程式以加載 settings 與 models
django_asgi_app = get_asgi_application()

application = ProtocolTypeRouter({
    # HTTP 請求交給 Django 原生 ASGI 處理
    "http": django_asgi_app,
    
    # WebSocket 預留路由與身份驗證骨架，開發者日後只需在 URLRouter 內新增路徑即可
    "websocket": AuthMiddlewareStack(
        URLRouter([
            # path('ws/some_path/', consumers.SomeConsumer.as_view()),
        ])
    ),
})
