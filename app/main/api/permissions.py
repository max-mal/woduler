from rest_framework import permissions
from app.settings import NODE_REGISTER_TOKEN, JOBS_API_TOKEN


class CanAccessJobsApi(permissions.BasePermission):
    def has_permission(self, request, _):
        if request.user.is_authenticated:
            return True

        token = str(request.GET.get('token', ''))
        if not token or token != JOBS_API_TOKEN:
            return False

        return True


class CanRegisterNode(permissions.BasePermission):
    def has_permission(self, request, _):
        token = str(request.GET.get('token', ''))
        if not token or token != NODE_REGISTER_TOKEN:
            return False

        return True
