from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from app.models import Notification


def send_notification(user, title, body, data=None):
    data = {key: str(value) for key, value in (data or {}).items()}
    data.setdefault("title", title)
    data.setdefault("body", body)
    data.setdefault("sent_at", timezone.localtime().isoformat())
    notification = Notification.objects.create(user=user, title=title, body=body, data=data)

    if not user.fcm_token:
        notification.error = "User fcm_token mavjud emas."
        notification.save(update_fields=["error"])
        return notification

    credentials_path = getattr(settings, "FIREBASE_CREDENTIALS_PATH", "")
    if not credentials_path:
        notification.error = "FIREBASE_CREDENTIALS_PATH sozlanmagan."
        notification.save(update_fields=["error"])
        return notification

    try:
        import firebase_admin
        from firebase_admin import credentials, messaging

        if not firebase_admin._apps:
            cred = credentials.Certificate(credentials_path)
            firebase_admin.initialize_app(cred)

        message = messaging.Message(
            notification=messaging.Notification(title=title, body=body),
            android=messaging.AndroidConfig(
                priority="high",
                ttl=timedelta(seconds=0),
                collapse_key=data.get("type", "notification"),
                notification=messaging.AndroidNotification(
                    channel_id="default",
                    sound="default",
                    default_sound=True,
                ),
            ),
            data=data,
            token=user.fcm_token,
        )
        messaging.send(message)
        notification.is_sent = True
    except Exception as exc:
        notification.error = str(exc)

    notification.save(update_fields=["is_sent", "error"])
    return notification
