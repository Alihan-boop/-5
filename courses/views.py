from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator
from django.db.models import Count
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Course, Enrollment
from .serializers import (
    CourseListSerializer, CourseDetailSerializer, CourseSummarySerializer,
    EnrollmentSerializer
)
from .permissions import IsOwnerOrReadOnly, IsEnrollmentStudentOrReadOnly, IsAuthenticatedOrReadOnly
from .filters import CourseFilter, EnrollmentFilter


class CourseViewSet(viewsets.ModelViewSet):
    """
    ViewSet для управления курсами.
    Поддерживает:
    - Полный CRUD
    - Фильтрацию, поиск и сортировку
    - Дополнительные действия (popular, summary)
    - Кэширование списка курсов
    """
    queryset = Course.objects.select_related('owner').annotate(
        enrollments_count=Count('enrollments')
    )
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = CourseFilter
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'title']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CourseDetailSerializer
        elif self.action == 'summary':
            return CourseSummarySerializer
        return CourseListSerializer

    def perform_create(self, serializer):
        """Устанавливаем owner автоматически"""
        serializer.save(owner=self.request.user)

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'level',
                openapi.IN_QUERY,
                description='Filter by level (beginner, intermediate, advanced)',
                type=openapi.TYPE_STRING
            ),
            openapi.Parameter(
                'search',
                openapi.IN_QUERY,
                description='Search in title and description',
                type=openapi.TYPE_STRING
            ),
            openapi.Parameter(
                'ordering',
                openapi.IN_QUERY,
                description='Order by field (created_at, title)',
                type=openapi.TYPE_STRING
            ),
        ],
        responses={200: CourseListSerializer(many=True)}
    )
    def list(self, request, *args, **kwargs):
        """Получить список курсов с фильтрацией, поиском и сортировкой"""
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        responses={200: CourseDetailSerializer()}
    )
    def retrieve(self, request, *args, **kwargs):
        """Получить детальную информацию о курсе"""
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        request_body=CourseListSerializer,
        responses={201: CourseDetailSerializer()}
    )
    def create(self, request, *args, **kwargs):
        """Создать новый курс"""
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        responses={200: CourseSummarySerializer(many=True)}
    )
    @action(
        detail=False, 
        methods=['get'], 
        permission_classes=[IsAuthenticatedOrReadOnly]
    )
    def popular(self, request):
        """
        Получить топ-5 курсов по количеству записей.
        
        Returns:
            - id: ID курса
            - title: Название курса
            - level: Уровень сложности
            - enrollments_count: Количество записей на курс
        """
        courses = Course.objects.annotate(
            enrollments_count=Count('enrollments')
        ).order_by('-enrollments_count')[:5]
        
        serializer = self.get_serializer(courses, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        responses={200: CourseSummarySerializer()}
    )
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticatedOrReadOnly])
    def summary(self, request, pk=None):
        """
        Получить краткую информацию о курсе.
        
        Возвращает:
        - id: ID курса
        - title: Название
        - level: Уровень
        - enrollments_count: Количество студентов
        """
        course = self.get_object()
        serializer = self.get_serializer(course)
        return Response(serializer.data)


class EnrollmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet для управления записями на курсы.
    Поддерживает вложенные маршруты через parent lookup.
    """
    permission_classes = [IsAuthenticated, IsEnrollmentStudentOrReadOnly]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = EnrollmentFilter
    ordering_fields = ['created_at', 'status']
    ordering = ['-created_at']
    serializer_class = EnrollmentSerializer

    def get_queryset(self):
        """Фильтруем записи по курсу из URL параметра"""
        course_id = self.kwargs.get('course_pk')
        queryset = Enrollment.objects.filter(course_id=course_id).select_related(
            'student', 'course'
        )
        return queryset

    def perform_create(self, serializer):
        """Устанавливаем student автоматически"""
        course_id = self.kwargs.get('course_pk')
        serializer.save(
            student=self.request.user,
            course_id=course_id
        )

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'course_pk',
                openapi.IN_PATH,
                description='Course ID',
                type=openapi.TYPE_INTEGER
            ),
            openapi.Parameter(
                'status',
                openapi.IN_QUERY,
                description='Filter by status (active, completed, dropped)',
                type=openapi.TYPE_STRING
            ),
        ],
        responses={200: EnrollmentSerializer(many=True)}
    )
    def list(self, request, *args, **kwargs):
        """Получить список записей на курс"""
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        request_body=EnrollmentSerializer,
        responses={201: EnrollmentSerializer()}
    )
    def create(self, request, *args, **kwargs):
        """Зарегистрироваться на курс"""
        return super().create(request, *args, **kwargs)


@swagger_auto_schema(
    method='post',
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={},
        required=[]
    ),
    responses={200: openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'token': openapi.Schema(
                type=openapi.TYPE_STRING,
                description='Auth token'
            )
        }
    )}
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_auth_token(request):
    """
    Получить токен аутентификации для пользователя.
    
    Требует аутентификации по сессии или базовой аутентификации.
    """
    from rest_framework.authtoken.models import Token
    token, created = Token.objects.get_or_create(user=request.user)
    return Response({'token': token.key})
