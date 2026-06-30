from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from .firebase import send_notification
from .models import Notification, User, Vacancy, VacancyApplication, News
from .permissions import IsTeacherRole, IsUserRole, IsAdminRole
from .services import expire_overdue_applications
from .serializers import (
    AuthResponseSerializer,
    FCMTokenSerializer,
    LoginSerializer,
    NotificationSerializer,
    ProfileSerializer,
    RegisterSerializer,
    TEACHER_DIRECTIONS,
    USER_DIRECTIONS,
    VacancyApplicationCardSerializer,
    VacancyApplicationDetailSerializer,
    VacancyCardSerializer,
    VacancyCreateSerializer,
    VacancyDetailSerializer,
    VacancyResultSubmitSerializer,
    VacancySubmitSerializer,
    UserApplicationCardSerializer,
    NewsSerializer,
    NewsCreateSerializer,
    TeacherApplicationDecisionSerializer,
    TeacherUserSerializer,
    AdminUserSerializer,
    AdminVacancySerializer,
    AdminLoginSerializer,
    AdminCreateUserSerializer,
)


login_request_schema = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["phone", "password"],
    properties={
        "phone": openapi.Schema(type=openapi.TYPE_STRING, example="+998901234567"),
        "password": openapi.Schema(type=openapi.TYPE_STRING, example="1234"),
    },
)

register_request_schema = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["phone", "password", "name", "surname", "direction"],
    properties={
        "phone": openapi.Schema(type=openapi.TYPE_STRING, example="+998901234567"),
        "password": openapi.Schema(type=openapi.TYPE_STRING, example="1234"),
        "name": openapi.Schema(type=openapi.TYPE_STRING, example="Ali"),
        "surname": openapi.Schema(type=openapi.TYPE_STRING, example="Valiyev"),
        "direction": openapi.Schema(type=openapi.TYPE_STRING, example="Mobile"),
    },
)

vacancy_create_request_schema = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["name", "description", "direction", "money", "deadline"],
    properties={
        "name": openapi.Schema(type=openapi.TYPE_STRING, example="string"),
        "description": openapi.Schema(type=openapi.TYPE_STRING, example="string"),
        "direction": openapi.Schema(type=openapi.TYPE_STRING, example="Mobile"),
        "money": openapi.Schema(type=openapi.TYPE_STRING, example="string"),
        "deadline": openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, example="2026-07-01T18:00:00+05:00"),
    },
)

vacancy_result_parameters = [
    openapi.Parameter(
        "apk_file",
        openapi.IN_FORM,
        type=openapi.TYPE_FILE,
        required=False,
        description="Mobile yo'nalish uchun .apk file",
    ),
    openapi.Parameter(
        "result_link",
        openapi.IN_FORM,
        type=openapi.TYPE_STRING,
        required=False,
        description="Figma/Backend/Web uchun link",
    ),
]


class BaseRegisterView(APIView):
    permission_classes = [AllowAny]
    role = None
    allowed_directions = None

    @swagger_auto_schema(
        request_body=register_request_schema,
        responses={201: AuthResponseSerializer},
    )
    def post(self, request):
        serializer = RegisterSerializer(
            data=request.data,
            context={
                "request": request,
                "role": self.role,
                "allowed_directions": self.allowed_directions,
            },
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(serializer.to_representation(user), status=status.HTTP_201_CREATED)


class BaseLoginView(APIView):
    permission_classes = [AllowAny]
    role = None

    @swagger_auto_schema(
        request_body=login_request_schema,
        responses={200: AuthResponseSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request, "role": self.role},
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserRegisterView(BaseRegisterView):
    role = User.Role.USER
    allowed_directions = USER_DIRECTIONS

    @swagger_auto_schema(
        tags=["User"],
        request_body=register_request_schema,
        responses={201: AuthResponseSerializer},
    )
    def post(self, request):
        return super().post(request)


class UserLoginView(BaseLoginView):
    role = User.Role.USER

    @swagger_auto_schema(
        tags=["User"],
        request_body=login_request_schema,
        responses={200: AuthResponseSerializer},
    )
    def post(self, request):
        return super().post(request)


class TeacherRegisterView(BaseRegisterView):
    role = User.Role.TEACHER
    allowed_directions = TEACHER_DIRECTIONS

    @swagger_auto_schema(
        tags=["Teacher"],
        request_body=register_request_schema,
        responses={201: AuthResponseSerializer},
    )
    def post(self, request):
        return super().post(request)


class TeacherLoginView(BaseLoginView):
    role = User.Role.TEACHER

    @swagger_auto_schema(
        tags=["Teacher"],
        request_body=login_request_schema,
        responses={200: AuthResponseSerializer},
    )
    def post(self, request):
        return super().post(request)


class AuthTokenRefreshView(TokenRefreshView):
    @swagger_auto_schema(tags=["All"])
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


@method_decorator(name="put", decorator=swagger_auto_schema(tags=["All"]))
@method_decorator(name="patch", decorator=swagger_auto_schema(tags=["All"]))
class FCMTokenUpdateView(generics.UpdateAPIView):
    serializer_class = FCMTokenSerializer

    def get_object(self):
        return self.request.user


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["All"]))
@method_decorator(name="put", decorator=swagger_auto_schema(tags=["All"]))
@method_decorator(name="patch", decorator=swagger_auto_schema(tags=["All"]))
class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer

    def get_object(self):
        return self.request.user


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["All"]))
class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        expire_overdue_applications()
        return self.request.user.notifications.all()


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["All"]))
class NotificationDetailView(generics.RetrieveAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        expire_overdue_applications()
        return Notification.objects.filter(user=self.request.user)


class NotificationReadView(APIView):
    @swagger_auto_schema(tags=["All"], responses={200: NotificationSerializer})
    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        notification.mark_as_read()
        serializer = NotificationSerializer(notification)
        return Response(serializer.data, status=status.HTTP_200_OK)


class NotificationReadAllView(APIView):
    @swagger_auto_schema(tags=["All"])
    def post(self, request):
        now = timezone.now()
        updated = Notification.objects.filter(user=request.user, is_read=False).update(
            is_read=True,
            read_at=now,
        )
        return Response({"updated": updated}, status=status.HTTP_200_OK)


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["All"]))
class VacancyListView(generics.ListAPIView):
    serializer_class = VacancyCardSerializer

    def get_queryset(self):
        expire_overdue_applications()
        return Vacancy.objects.filter(is_active=True).select_related("teacher").prefetch_related("applications")


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["All"]))
class VacancyDetailView(generics.RetrieveAPIView):
    serializer_class = VacancyDetailSerializer

    def get_queryset(self):
        expire_overdue_applications()
        return Vacancy.objects.filter(is_active=True).select_related("teacher")


class TeacherVacancyCreateView(generics.CreateAPIView):
    permission_classes = [IsTeacherRole]
    serializer_class = VacancyCreateSerializer

    @swagger_auto_schema(
        tags=["Teacher"],
        request_body=vacancy_create_request_schema,
        responses={201: VacancyCreateSerializer},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


@method_decorator(name="post", decorator=swagger_auto_schema(tags=["User"]))
class UserVacancySubmitView(generics.CreateAPIView):
    permission_classes = [IsUserRole]
    queryset = VacancyApplication.objects.none()
    serializer_class = VacancySubmitSerializer

    def perform_create(self, serializer):
        if not self.request.user.is_verified:
            raise serializers.ValidationError({"detail": "Faqat tizim ma'muri tomonidan tasdiqlangan o'quvchilar ariza yuborishi mumkin."})

        expire_overdue_applications()
        vacancy = get_object_or_404(Vacancy, pk=self.kwargs["pk"], is_active=True)
        application = serializer.save(vacancy=vacancy, user=self.request.user)
        send_notification(
            vacancy.teacher,
            "Yangi ariza",
            f"{self.request.user.name} {self.request.user.surname} sizning vakansiyangizga ariza yubordi.",
            {
                "type": "vacancy_application",
                "application_id": application.id,
                "vacancy_id": vacancy.id,
            },
        )


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["User"]))
class UserApplicationListView(generics.ListAPIView):
    permission_classes = [IsUserRole]
    serializer_class = UserApplicationCardSerializer

    def get_queryset(self):
        expire_overdue_applications()
        if getattr(self, "swagger_fake_view", False):
            return VacancyApplication.objects.none()
        return (
            VacancyApplication.objects.filter(user=self.request.user)
            .select_related("vacancy", "vacancy__teacher")
        )


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["User"]))
class UserApplicationDetailView(generics.RetrieveAPIView):
    permission_classes = [IsUserRole]
    serializer_class = VacancyApplicationDetailSerializer

    def get_queryset(self):
        expire_overdue_applications()
        if getattr(self, "swagger_fake_view", False):
            return VacancyApplication.objects.none()
        return (
            VacancyApplication.objects.filter(user=self.request.user)
            .select_related("vacancy", "vacancy__teacher", "user")
        )


class UserVacancyResultSubmitView(APIView):
    permission_classes = [IsUserRole]
    parser_classes = [MultiPartParser, FormParser]

    @swagger_auto_schema(
        tags=["User"],
        manual_parameters=vacancy_result_parameters,
        responses={200: VacancyApplicationDetailSerializer},
    )
    def post(self, request, pk):
        expire_overdue_applications()
        application = get_object_or_404(
            VacancyApplication.objects.select_related("vacancy", "vacancy__teacher", "user"),
            pk=pk,
            user=request.user,
            status=VacancyApplication.Status.ACCEPTED,
        )

        serializer = VacancyResultSubmitSerializer(
            application,
            data=request.data,
            partial=True,
            context={"application": application, "request": request},
        )
        serializer.is_valid(raise_exception=True)
        application = serializer.save(
            status=VacancyApplication.Status.SUBMITTED,
            submitted_at=timezone.now(),
        )
        detail_serializer = VacancyApplicationDetailSerializer(
            application,
            context={"request": request},
        )
        result_data = {
            "type": "vacancy_result_submitted",
            "application_id": application.id,
            "vacancy_id": application.vacancy_id,
            "result_type": detail_serializer.data["result_type"],
            "download_url": detail_serializer.data["download_url"] or "",
            "open_url": detail_serializer.data["open_url"] or "",
        }
        send_notification(
            application.vacancy.teacher,
            "Natija yuborildi",
            f"{request.user.name} {request.user.surname} vacancy natijasini yubordi.",
            result_data,
        )
        return Response(detail_serializer.data, status=status.HTTP_200_OK)


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["Teacher"]))
class TeacherApplicationListView(generics.ListAPIView):
    permission_classes = [IsTeacherRole]
    serializer_class = VacancyApplicationCardSerializer

    def get_queryset(self):
        expire_overdue_applications()
        if getattr(self, "swagger_fake_view", False):
            return VacancyApplication.objects.none()
        return (
            VacancyApplication.objects.filter(vacancy__teacher=self.request.user)
            .select_related("vacancy", "user")
        )


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["Teacher"]))
class TeacherApplicationDetailView(generics.RetrieveAPIView):
    permission_classes = [IsTeacherRole]
    serializer_class = VacancyApplicationDetailSerializer

    def get_queryset(self):
        expire_overdue_applications()
        if getattr(self, "swagger_fake_view", False):
            return VacancyApplication.objects.none()
        return (
            VacancyApplication.objects.filter(vacancy__teacher=self.request.user)
            .select_related("vacancy", "vacancy__teacher", "user")
        )


class TeacherApplicationDecisionView(APIView):
    permission_classes = [IsTeacherRole]

    @swagger_auto_schema(
        tags=["Teacher"],
        request_body=TeacherApplicationDecisionSerializer,
        responses={200: VacancyApplicationDetailSerializer},
    )
    def post(self, request, pk, decision):
        expire_overdue_applications()
        if decision not in ("accept", "reject"):
            return Response(
                {"detail": "decision faqat accept yoki reject bo'lishi kerak."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = TeacherApplicationDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        teacher_description = serializer.validated_data["description"]

        application = get_object_or_404(
            VacancyApplication.objects.select_related("vacancy", "user"),
            pk=pk,
            vacancy__teacher=request.user,
        )

        application.teacher_description = teacher_description

        if decision == "accept":
            application.status = VacancyApplication.Status.ACCEPTED
            application.accepted_at = timezone.now()
            application.vacancy.is_active = False
            application.vacancy.save(update_fields=["is_active", "updated_at"])
            title = "Arizangiz qabul qilindi"
            body = f"Sizning arizangiz qabul qilindi. Izoh: {teacher_description}"
        else:
            application.status = VacancyApplication.Status.REJECTED
            title = "Arizangiz qabul qilinmadi"
            body = f"Sizning arizangiz qabul qilinmadi. Izoh: {teacher_description}"

        application.save(update_fields=["status", "accepted_at", "teacher_description", "updated_at"])
        send_notification(
            application.user,
            title,
            body,
            {
                "type": "vacancy_application_decision",
                "application_id": application.id,
                "vacancy_id": application.vacancy_id,
                "status": application.status,
                "teacher_description": teacher_description,
            },
        )
        detail_serializer = VacancyApplicationDetailSerializer(application, context={"request": request})
        return Response(detail_serializer.data, status=status.HTTP_200_OK)


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["All"]))
class NewsListView(generics.ListAPIView):
    serializer_class = NewsSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.role == User.Role.USER:
            return News.objects.filter(Q(user__isnull=True) | Q(user=user)).select_related("teacher", "user")
        return News.objects.all().select_related("teacher", "user")


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["All"]))
class NewsDetailView(generics.RetrieveAPIView):
    serializer_class = NewsSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.role == User.Role.USER:
            return News.objects.filter(Q(user__isnull=True) | Q(user=user)).select_related("teacher", "user")
        return News.objects.all().select_related("teacher", "user")


class TeacherNewsCreateView(generics.CreateAPIView):
    permission_classes = [IsTeacherRole]
    serializer_class = NewsCreateSerializer

    @swagger_auto_schema(
        tags=["Teacher"],
        responses={201: NewsSerializer},
    )
    def perform_create(self, serializer):
        news = serializer.save()
        
        # Notify only target user if specified, otherwise notify all users
        if news.user:
            send_notification(
                news.user,
                f"Shaxsiy yangilik: {news.title}",
                news.content[:100],
                {
                    "type": "news",
                    "news_id": str(news.id),
                }
            )
        else:
            users = User.objects.filter(role=User.Role.USER, is_active=True)
            for user in users:
                send_notification(
                    user,
                    f"Yangilik: {news.title}",
                    news.content[:100],
                    {
                        "type": "news",
                        "news_id": str(news.id),
                    }
                )


@method_decorator(name="get", decorator=swagger_auto_schema(tags=["Teacher"]))
class TeacherUserListView(generics.ListAPIView):
    permission_classes = [IsTeacherRole]
    serializer_class = TeacherUserSerializer
    queryset = User.objects.filter(role=User.Role.USER, is_active=True).order_by("name", "surname")


# ==========================================
# ADMIN VIEWS
# ==========================================

class AdminLoginView(APIView):
    permission_classes = [AllowAny]
    role = User.Role.ADMIN

    @swagger_auto_schema(
        tags=["Admin"],
        request_body=login_request_schema,
        responses={200: AuthResponseSerializer},
    )
    def post(self, request):
        serializer = AdminLoginSerializer(
            data=request.data,
            context={"request": request, "role": self.role},
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AdminDashboardStatsView(APIView):
    permission_classes = [IsAdminRole]

    @swagger_auto_schema(tags=["Admin"])
    def get(self, request):
        total_users = User.objects.filter(role=User.Role.USER).count()
        total_teachers = User.objects.filter(role=User.Role.TEACHER).count()
        total_vacancies = Vacancy.objects.count()
        total_applications = VacancyApplication.objects.count()
        total_news = News.objects.count()

        return Response({
            "total_users": total_users,
            "total_teachers": total_teachers,
            "total_vacancies": total_vacancies,
            "total_applications": total_applications,
            "total_news": total_news,
        }, status=status.HTTP_200_OK)


class AdminUsersListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AdminUserSerializer
    queryset = User.objects.exclude(role=User.Role.ADMIN).order_by("-created_at")

    @swagger_auto_schema(tags=["Admin"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class AdminVacanciesListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AdminVacancySerializer
    queryset = Vacancy.objects.all().select_related("teacher").order_by("-created_at")

    @swagger_auto_schema(tags=["Admin"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class AdminCreateUserView(APIView):
    permission_classes = [IsAdminRole]

    @swagger_auto_schema(
        tags=["Admin"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=["phone", "password", "name", "surname", "direction", "role"],
            properties={
                "phone": openapi.Schema(type=openapi.TYPE_STRING),
                "password": openapi.Schema(type=openapi.TYPE_STRING),
                "name": openapi.Schema(type=openapi.TYPE_STRING),
                "surname": openapi.Schema(type=openapi.TYPE_STRING),
                "direction": openapi.Schema(type=openapi.TYPE_STRING),
                "role": openapi.Schema(type=openapi.TYPE_STRING, enum=["USER", "TEACHER"]),
            },
        ),
        responses={201: AdminUserSerializer},
    )
    def post(self, request):
        serializer = AdminCreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(AdminUserSerializer(user).data, status=status.HTTP_201_CREATED)



