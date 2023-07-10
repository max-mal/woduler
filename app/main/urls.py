from django.urls import path
from main.api import views as api_views

urlpatterns = [
    path('jobs', api_views.JobViewSet.as_view({
        'get': 'list',
        'post': 'post'
    })),
    path('jobs/<str:uuid>', api_views.JobViewSet.as_view({
        'get': 'retrieve',
    })),
    path('jobs/<str:uuid>/cancel', api_views.JobViewSet.as_view({
        'post': 'cancel',
    })),
    path('node/register', api_views.NodeRegisterViewSet.as_view()),
    path('node/ping', api_views.NodePingViewSet.as_view()),
    path('node/jobs', api_views.AssignedJobsViewSet.as_view()),
    path('node/jobs/update', api_views.JobsStatusUpdateViewSet.as_view()),
]
