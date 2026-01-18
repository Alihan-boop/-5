from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from . import views

# Основной router для курсов
router = DefaultRouter()
router.register(r'courses', views.CourseViewSet, basename='course')

# Вложенный router для записей на курсы
courses_router = routers.NestedDefaultRouter(router, 'courses', lookup='course')
courses_router.register(r'enrollments', views.EnrollmentViewSet, basename='course-enrollments')

app_name = 'courses'

urlpatterns = [
    # API маршруты
    path('', include(router.urls)),
    path('', include(courses_router.urls)),
    
    # Аутентификация
    path('auth/token/', views.get_auth_token, name='get-token'),]