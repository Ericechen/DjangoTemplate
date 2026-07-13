import logging
import threading
import os
from email.mime.image import MIMEImage
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.db import connection
from django.template.loader import render_to_string
import sys

logger = logging.getLogger(__name__)

def send_verification_email(email, code):
    """
    非同步發送包含 6 碼驗證碼的重設密碼信件。
    """
    is_testing = (
        getattr(settings, 'TESTING', False) or 
        'test' in sys.argv or 
        any('pytest' in arg for arg in sys.argv)
    )

    def _send():
        try:
            # Render templates
            email_context = {
                'code': code,
                'logo_url': f"{getattr(settings, 'SITE_URL', 'http://localhost:8000')}/static/image/Logo_name.png",
                'embed_logo': True,
            }
            
            text_content = render_to_string('emails/verification_code.txt', email_context)
            html_content = render_to_string('emails/verification_code.html', email_context)
            
            from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'webmaster@localhost')
            
            msg = EmailMultiAlternatives(
                subject="【系統通知】您的密碼重設驗證碼",
                body=text_content,
                from_email=from_email,
                to=[email]
            )
            msg.attach_alternative(html_content, "text/html")
            
            logo_path = os.path.join(settings.BASE_DIR, 'static', 'image', 'Logo_name.png')
            if os.path.exists(logo_path):
                with open(logo_path, 'rb') as f:
                     msg_img = MIMEImage(f.read())
                     msg_img.add_header('Content-ID', '<email_logo>')
                     msg_img.add_header('Content-Disposition', 'inline', filename='Logo_name.png')
                     msg.attach(msg_img)
            else:
                logger.warning(f"Email logo path does not exist: {logo_path}")

            msg.send()
            logger.info(f"Successfully sent password reset code to {email}")
        except Exception as e:
            logger.error(f"Failed to send password reset code to {email}: {e}")
        finally:
            if not is_testing:
                connection.close()

    # 如果在測試環境，同步發送以便測試
    if is_testing:
        _send()
    else:
        from django.db import transaction as db_transaction
        db_transaction.on_commit(lambda: threading.Thread(target=_send, daemon=True).start())
