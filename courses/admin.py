from django.contrib import admin
from .models import Course, Enrollment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'level', 'owner', 'created_at', 'enrollments_count')
    list_filter = ('level', 'created_at', 'owner')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

    def enrollments_count(self, obj):
        return obj.enrollments.count()
    enrollments_count.short_description = 'Enrollments'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'status', 'created_at')
    list_filter = ('status', 'created_at', 'course__level')
    search_fields = ('student__username', 'course__title')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ('course', 'student')
        return self.readonly_fields
