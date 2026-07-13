from django.dispatch import receiver
from django.db.models.signals import post_save
from django.contrib.auth import get_user_model
from allauth.account.signals import password_changed

User = get_user_model()

@receiver(password_changed)
def handle_password_changed(sender, request, user, **kwargs):
    """
    When the user changes their password, mark is_first_login as False.
    """
    if user.is_first_login:
        user.is_first_login = False
        user.save(update_fields=['is_first_login'])
