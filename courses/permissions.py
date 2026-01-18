from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Позволяет редактировать только владельцу объекта.
    Остальным доступно только чтение.
    """

    def has_object_permission(self, request, view, obj):
        # Доступ на чтение для всех
        if request.method in permissions.SAFE_METHODS:
            return True

        # Доступ на запись только для владельца или staff
        return obj.owner == request.user or request.user.is_staff


class IsOwner(permissions.BasePermission):
    """
    Позволяет только владельцу объекта редактировать его.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.owner == request.user or request.user.is_staff


class IsEnrollmentStudentOrReadOnly(permissions.BasePermission):
    """
    Позволяет студенту редактировать свою запись на курс.
    Владелец курса может видеть все записи.
    """

    def has_object_permission(self, request, view, obj):
        # Доступ на чтение для владельца курса
        if request.method in permissions.SAFE_METHODS:
            if obj.course.owner == request.user or request.user.is_staff:
                return True
            # Студент может видеть свою запись
            if obj.student == request.user:
                return True
            return False

        # Доступ на запись только для студента или staff
        return obj.student == request.user or request.user.is_staff


class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    """
    Авторизованные пользователи могут создавать и редактировать.
    Неавторизованные только читают.
    """

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)
