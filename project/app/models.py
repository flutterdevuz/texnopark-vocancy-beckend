import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError("Telefon raqam kiritilishi shart.")

        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser is_staff=True bo'lishi kerak.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser is_superuser=True bo'lishi kerak.")

        return self.create_user(phone, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        USER = "USER", "User"
        TEACHER = "TEACHER", "Teacher"

    class Direction(models.TextChoices):
        MOBILE = "Mobile", "Mobile"
        BACKEND = "Backend", "Backend"
        WEB = "Web", "Web"
        FIGMA = "Figma", "Figma"
        ROBOTOTEXNIKA = "Robototexnika", "Robototexnika"
        SMM = "SMM", "SMM"
        MOBILOGRAF = "Mobilograf", "Mobilograf"
        MOBILE_TEACHER = "Mobile Teacher", "Mobile Teacher"
        BACKEND_TEACHER = "Backend Teacher", "Backend Teacher"
        WEB_TEACHER = "Web Teacher", "Web Teacher"
        ROBOTOTEXNIKA_TEACHER = "Robototexnika Teacher", "Robototexnika Teacher"
        SMM_TEACHER = "SMM Teacher", "SMM Teacher"
        FIGMA_TEACHER = "Figma Teacher", "Figma Teacher"
        MOBILOGRAF_TEACHER = "Mobilograf Teacher", "Mobilograf Teacher"

    id = models.UUIDField(primary_key=True, editable=False)
    phone = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=150)
    surname = models.CharField(max_length=150)
    direction = models.CharField(max_length=32, choices=Direction.choices)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.USER)
    fcm_token = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["name", "surname", "direction"]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = uuid.uuid5(uuid.NAMESPACE_DNS, f"{self.role}:{self.phone}")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.phone} ({self.role})"


class Vacancy(models.Model):
    class Status(models.TextChoices):
        NEW = "NEW", "Yangi"
        APPLIED = "APPLIED", "Ariza yuborilgan"
        COMPLETED = "COMPLETED", "Topshirib bo'lingan"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name="vacancies")
    name = models.CharField(max_length=255)
    description = models.TextField()
    direction = models.CharField(max_length=32, choices=User.Direction.choices)
    money = models.DecimalField(max_digits=12, decimal_places=2)
    deadline = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.name

    def update_status(self):
        """Arizalar asosida statusni avtomatik yangilaydi"""
        from django.utils import timezone
        apps = self.applications.all()
        if apps.filter(status=VacancyApplication.Status.SUBMITTED).exists():
            new_status = self.Status.COMPLETED
        elif self.deadline and self.deadline < timezone.now():
            new_status = self.Status.COMPLETED
        elif apps.filter(status__in=[VacancyApplication.Status.PENDING, VacancyApplication.Status.ACCEPTED]).exists():
            new_status = self.Status.APPLIED
        else:
            new_status = self.Status.NEW

        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=["status"])


class VacancyApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        SUBMITTED = "SUBMITTED", "Submitted"
        EXPIRED = "EXPIRED", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name="applications")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="vacancy_applications")
    description = models.TextField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    accepted_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    apk_file = models.FileField(upload_to="vacancy_results/apk/", null=True, blank=True)
    result_link = models.URLField(blank=True)
    teacher_description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.user} -> {self.vacancy}"


class News(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    content = models.TextField()
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name="news")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="personal_news", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.title


class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=255)
    body = models.TextField()
    data = models.JSONField(default=dict, blank=True)
    is_sent = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.title} -> {self.user.phone}"

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at"])


# ---- Signals ----
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=VacancyApplication)
def update_vacancy_status_on_application_change(sender, instance, **kwargs):
    """VacancyApplication o'zgarganda, bog'liq Vacancy'ning statusini yangilaydi"""
    try:
        instance.vacancy.update_status()
    except Exception:
        pass
