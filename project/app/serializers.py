from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Notification, User, Vacancy, VacancyApplication, News


USER_DIRECTIONS = [
    User.Direction.MOBILE,
    User.Direction.BACKEND,
    User.Direction.WEB,
    User.Direction.FIGMA,
    User.Direction.ROBOTOTEXNIKA,
    User.Direction.SMM,
    User.Direction.MOBILOGRAF,
]

TEACHER_DIRECTIONS = [
    User.Direction.MOBILE_TEACHER,
    User.Direction.BACKEND_TEACHER,
    User.Direction.WEB_TEACHER,
    User.Direction.FIGMA_TEACHER,
    User.Direction.ROBOTOTEXNIKA_TEACHER,
    User.Direction.SMM_TEACHER,
    User.Direction.MOBILOGRAF_TEACHER,
]


def build_tokens(user):
    refresh = RefreshToken.for_user(user)
    claims = {
        "user_id": str(user.id),
        "phone": user.phone,
        "name": user.name,
        "surname": user.surname,
        "direction": user.direction,
        "role": user.role,
    }

    for key, value in claims.items():
        refresh[key] = value

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


class AuthResponseSerializer(serializers.Serializer):
    refresh = serializers.CharField()
    access = serializers.CharField()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.RegexField(
        regex=r"^\d{4}$",
        write_only=True,
        error_messages={"invalid": "Parol 4 xonali raqam bo'lishi kerak. Masalan: 1234"},
    )

    class Meta:
        model = User
        fields = ("id", "phone", "password", "name", "surname", "direction")
        read_only_fields = ("id",)

    def validate_direction(self, value):
        allowed_directions = self.context["allowed_directions"]
        if value not in allowed_directions:
            raise serializers.ValidationError("Yo'nalish noto'g'ri tanlangan.")
        return value

    def create(self, validated_data):
        role = self.context["role"]
        return User.objects.create_user(role=role, **validated_data)

    def to_representation(self, instance):
        return build_tokens(instance)


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.RegexField(
        regex=r"^\d{4}$",
        write_only=True,
        error_messages={"invalid": "Parol 4 xonali raqam bo'lishi kerak. Masalan: 1234"},
    )

    def validate(self, attrs):
        role = self.context["role"]
        user = authenticate(
            request=self.context.get("request"),
            phone=attrs["phone"],
            password=attrs["password"],
        )

        if user is None or user.role != role:
            raise serializers.ValidationError("Telefon raqam yoki parol noto'g'ri.")

        attrs["user"] = user
        return attrs

    def to_representation(self, instance):
        return build_tokens(instance["user"])


class AdminLoginSerializer(serializers.Serializer):
    """Admin uchun login serializer - parolda raqam cheklovlari yo'q"""
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        role = self.context["role"]
        user = authenticate(
            request=self.context.get("request"),
            phone=attrs["phone"],
            password=attrs["password"],
        )

        if user is None or user.role != role:
            raise serializers.ValidationError("Telefon raqam yoki parol noto'g'ri.")

        attrs["user"] = user
        return attrs

    def to_representation(self, instance):
        return build_tokens(instance["user"])


class FCMTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("fcm_token",)


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "phone", "name", "surname", "direction", "role", "fcm_token", "created_at")
        read_only_fields = ("id", "phone", "role", "created_at")

    def validate_direction(self, value):
        user = self.context["request"].user
        allowed_directions = TEACHER_DIRECTIONS if user.role == User.Role.TEACHER else USER_DIRECTIONS
        if value not in allowed_directions:
            raise serializers.ValidationError("Yo'nalish role uchun noto'g'ri tanlangan.")
        return value


class VacancyCardSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.name", read_only=True)
    teacher_surname = serializers.CharField(source="teacher.surname", read_only=True)

    class Meta:
        model = Vacancy
        fields = ("id", "name", "teacher_name", "teacher_surname", "money", "direction", "deadline", "status")


class VacancyDetailSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.name", read_only=True)
    teacher_surname = serializers.CharField(source="teacher.surname", read_only=True)

    class Meta:
        model = Vacancy
        fields = (
            "id",
            "name",
            "teacher_name",
            "teacher_surname",
            "description",
            "direction",
            "money",
            "deadline",
            "created_at",
        )


class VacancyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vacancy
        fields = ("id", "name", "description", "direction", "money", "deadline")
        read_only_fields = ("id",)
        extra_kwargs = {"deadline": {"required": True, "allow_null": False}}

    def validate_direction(self, value):
        if value not in USER_DIRECTIONS:
            raise serializers.ValidationError("Vacancy direction faqat oddiy yo'nalish bo'lishi kerak.")
        return value

    def validate_deadline(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Vacancy tugatish muddati hozirgi vaqtdan keyin bo'lishi kerak.")
        return value

    def create(self, validated_data):
        return Vacancy.objects.create(teacher=self.context["request"].user, **validated_data)


class VacancySubmitSerializer(serializers.ModelSerializer):
    class Meta:
        model = VacancyApplication
        fields = ("id", "description")
        read_only_fields = ("id",)


class VacancyApplicationCardSerializer(serializers.ModelSerializer):
    applicant_name = serializers.CharField(source="user.name", read_only=True)
    applicant_surname = serializers.CharField(source="user.surname", read_only=True)
    vacancy_name = serializers.CharField(source="vacancy.name", read_only=True)

    class Meta:
        model = VacancyApplication
        fields = ("id", "applicant_name", "applicant_surname", "vacancy_name", "status", "created_at")


class UserApplicationCardSerializer(serializers.ModelSerializer):
    vacancy_name = serializers.CharField(source="vacancy.name", read_only=True)
    teacher_name = serializers.CharField(source="vacancy.teacher.name", read_only=True)
    teacher_surname = serializers.CharField(source="vacancy.teacher.surname", read_only=True)

    class Meta:
        model = VacancyApplication
        fields = ("id", "vacancy_name", "teacher_name", "teacher_surname", "status", "created_at")


class VacancyApplicationDetailSerializer(serializers.ModelSerializer):
    applicant_id = serializers.UUIDField(source="user.id", read_only=True)
    applicant_phone = serializers.CharField(source="user.phone", read_only=True)
    applicant_name = serializers.CharField(source="user.name", read_only=True)
    applicant_surname = serializers.CharField(source="user.surname", read_only=True)
    applicant_direction = serializers.CharField(source="user.direction", read_only=True)
    vacancy = VacancyDetailSerializer(read_only=True)
    apk_file = serializers.FileField(read_only=True)
    result_type = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    open_url = serializers.SerializerMethodField()

    class Meta:
        model = VacancyApplication
        fields = (
            "id",
            "status",
            "description",
            "vacancy",
            "applicant_id",
            "applicant_phone",
            "applicant_name",
            "applicant_surname",
            "applicant_direction",
            "apk_file",
            "result_link",
            "result_type",
            "download_url",
            "open_url",
            "teacher_description",
            "accepted_at",
            "submitted_at",
            "created_at",
            "updated_at",
        )

    def get_result_type(self, obj):
        if obj.apk_file:
            return "apk_file"
        if obj.result_link:
            return "link"
        return None

    def get_download_url(self, obj):
        if not obj.apk_file:
            return None

        request = self.context.get("request")
        url = obj.apk_file.url
        return request.build_absolute_uri(url) if request else url

    def get_open_url(self, obj):
        if obj.result_link:
            return obj.result_link
        return self.get_download_url(obj)


class VacancyResultSubmitSerializer(serializers.ModelSerializer):
    class Meta:
        model = VacancyApplication
        fields = ("apk_file", "result_link")

    def validate(self, attrs):
        application = self.context["application"]
        direction = application.vacancy.direction

        if direction == User.Direction.MOBILE:
            if not attrs.get("apk_file") and not application.apk_file:
                raise serializers.ValidationError({"apk_file": "Mobile vacancy uchun apk_file majburiy."})
            file_obj = attrs.get("apk_file")
            if file_obj and not file_obj.name.lower().endswith(".apk"):
                raise serializers.ValidationError({"apk_file": "Faqat .apk file qabul qilinadi."})
            attrs["result_link"] = ""
        elif direction in (User.Direction.FIGMA, User.Direction.BACKEND, User.Direction.WEB):
            if not attrs.get("result_link") and not application.result_link:
                raise serializers.ValidationError({"result_link": "Bu yo'nalish uchun link majburiy."})
            attrs["apk_file"] = None

        return attrs


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "title", "body", "data", "is_sent", "is_read", "read_at", "error", "created_at")


class AdminUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ("id", "phone", "name", "surname", "direction", "role", "is_active", "password", "created_at")
        read_only_fields = ("id", "created_at")

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = User.objects.create_user(**validated_data)
        if password:
            user.set_password(password)
            user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class AdminVacancySerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.name", read_only=True)
    teacher_surname = serializers.CharField(source="teacher.surname", read_only=True)
    teacher_phone = serializers.CharField(source="teacher.phone", read_only=True)

    class Meta:
        model = Vacancy
        fields = (
            "id",
            "name",
            "description",
            "direction",
            "money",
            "deadline",
            "is_active",
            "teacher_name",
            "teacher_surname",
            "teacher_phone",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class NewsSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.name", read_only=True)
    teacher_surname = serializers.CharField(source="teacher.surname", read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)
    user_surname = serializers.CharField(source="user.surname", read_only=True)
    user_phone = serializers.CharField(source="user.phone", read_only=True)

    class Meta:
        model = News
        fields = (
            "id",
            "title",
            "content",
            "teacher_name",
            "teacher_surname",
            "user",
            "user_name",
            "user_surname",
            "user_phone",
            "created_at",
            "updated_at",
        )


class NewsCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = News
        fields = ("id", "title", "content", "user")
        read_only_fields = ("id",)

    def create(self, validated_data):
        return News.objects.create(teacher=self.context["request"].user, **validated_data)


class TeacherApplicationDecisionSerializer(serializers.Serializer):
    description = serializers.CharField(required=True, allow_blank=False, help_text="Qabul qilish yoki rad etish sababi/tavsifi")


class TeacherUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "phone", "name", "surname", "direction")


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "phone", "name", "surname", "direction", "role", "is_active", "is_verified", "created_at")
        read_only_fields = ("id", "created_at")


class AdminVacancySerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.name", read_only=True)
    teacher_surname = serializers.CharField(source="teacher.surname", read_only=True)

    class Meta:
        model = Vacancy
        fields = ("id", "name", "description", "teacher", "teacher_name", "teacher_surname", "money", "direction", "deadline", "created_at", "updated_at")

class AdminCreateUserSerializer(serializers.ModelSerializer):
    """Admin tomonidan foydalanuvchi yoki o'qituvchi qo'shish uchun"""
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("id", "phone", "password", "name", "surname", "direction", "role")
        read_only_fields = ("id",)

    def validate(self, attrs):
        role = attrs.get("role")
        direction = attrs.get("direction")
        if role == User.Role.USER and direction not in USER_DIRECTIONS:
            raise serializers.ValidationError({"direction": "O'quvchi uchun yo'nalish noto'g'ri."})
        if role == User.Role.TEACHER and direction not in TEACHER_DIRECTIONS:
            raise serializers.ValidationError({"direction": "O'qituvchi uchun yo'nalish noto'g'ri."})
        return attrs

    def create(self, validated_data):
        role = validated_data.pop("role", User.Role.USER)
        return User.objects.create_user(role=role, is_verified=True, **validated_data)
