from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Course, Enrollment


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class EnrollmentSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)

    class Meta:
        model = Enrollment
        fields = ['id', 'course', 'course_title', 'student', 'status', 'created_at']
        read_only_fields = ['id', 'student', 'created_at']

    def validate_status(self, value):
        allowed_statuses = dict(Enrollment.STATUS_CHOICES).keys()
        if value not in allowed_statuses:
            raise serializers.ValidationError(
                f"Invalid status. Allowed values: {', '.join(allowed_statuses)}"
            )
        return value

    def validate(self, attrs):
        # Check if student is already enrolled in this course
        request = self.context.get('request')
        if request and request.method == 'POST':
            course = attrs.get('course')
            student = request.user
            
            if Enrollment.objects.filter(course=course, student=student).exists():
                raise serializers.ValidationError(
                    "You are already enrolled in this course."
                )
        return attrs


class CourseListSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    enrollments_count = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'title', 'level', 'owner', 'enrollments_count', 'created_at']
        read_only_fields = ['id', 'owner', 'created_at']

    def get_enrollments_count(self, obj):
        return obj.enrollments.count()


class CourseDetailSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    enrollments = EnrollmentSerializer(many=True, read_only=True)
    enrollments_count = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            'id', 'title', 'description', 'level', 'owner', 
            'enrollments', 'enrollments_count', 'created_at'
        ]
        read_only_fields = ['id', 'owner', 'created_at']

    def get_enrollments_count(self, obj):
        return obj.enrollments.count()


class CourseSummarySerializer(serializers.ModelSerializer):
    enrollments_count = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'title', 'level', 'enrollments_count']

    def get_enrollments_count(self, obj):
        return obj.enrollments.count()
