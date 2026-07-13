from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()

class Command(BaseCommand):
    help = '自動建立本地測試用超級管理員與一般使用者 (種子數據)'

    def handle(self, *args, **options):
        self.stdout.write('正在初始化 Django 測試數據...')
        
        # 1. 建立超級管理員
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='adminpassword123'
            )
            self.stdout.write(self.style.SUCCESS('超級管理員建立成功: admin / adminpassword123'))
        else:
            self.stdout.write('超級管理員 admin 已存在，跳過。')

        # 2. 建立一般使用者
        if not User.objects.filter(username='user').exists():
            User.objects.create_user(
                username='user',
                email='user@example.com',
                password='userpassword123'
            )
            self.stdout.write(self.style.SUCCESS('一般使用者建立成功: user / userpassword123'))
        else:
            self.stdout.write('一般使用者 user 已存在，跳過。')

        self.stdout.write(self.style.SUCCESS('測試種子數據初始化完成！'))
