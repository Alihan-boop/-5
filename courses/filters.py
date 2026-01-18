import django_filters
from .models import Course, Enrollment


class CourseFilter(django_filters.FilterSet):
    """
    Фильтры для курсов.
    - level: фильтрация по уровню сложности
    - created_after: курсы, созданные после указанной даты
    - created_before: курсы, созданные до указанной даты
    """
    
    level = django_filters.ChoiceFilter(
        choices=Course._meta.get_field('level').choices
    )
    created_after = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte'
    )
    created_before = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte'
    )

    class Meta:
        model = Course
        fields = ['level', 'created_after', 'created_before']


class EnrollmentFilter(django_filters.FilterSet):
    """
    Фильтры для записей на курсы.
    - status: фильтрация по статусу
    """
    
    status = django_filters.ChoiceFilter(
        choices=Enrollment.STATUS_CHOICES
    )

    class Meta:
        model = Enrollment
        fields = ['status']
