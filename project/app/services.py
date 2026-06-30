from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .firebase import send_notification
from .models import VacancyApplication


def expire_overdue_applications():
    now = timezone.now()
    applications = (
        VacancyApplication.objects.select_related("vacancy", "vacancy__teacher", "user")
        .filter(status=VacancyApplication.Status.ACCEPTED, vacancy__deadline__lt=now)
    )

    for application in applications:
        with transaction.atomic():
            vacancy = application.vacancy
            duration = vacancy.deadline - vacancy.created_at
            if duration <= timedelta(0):
                duration = timedelta(days=1)

            vacancy.is_active = True
            vacancy.deadline = now + duration
            vacancy.save(update_fields=["is_active", "deadline", "updated_at"])

            application.status = VacancyApplication.Status.EXPIRED
            application.save(update_fields=["status", "updated_at"])

        data = {
            "type": "vacancy_deadline_expired",
            "application_id": application.id,
            "vacancy_id": vacancy.id,
            "new_deadline": vacancy.deadline.isoformat(),
        }
        send_notification(
            application.user,
            "Muddat o'tkazib yuborildi",
            f"Siz muddatdan o'tkazib yubordingiz. Vacancy ID: {vacancy.id}",
            data,
        )
        send_notification(
            vacancy.teacher,
            "Vacancy qayta qo'yildi",
            f"Vacancy qayta qo'yildi. Vacancy ID: {vacancy.id}",
            data,
        )
