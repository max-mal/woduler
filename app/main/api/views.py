from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework import mixins
from rest_framework.response import Response
from rest_framework import status
from django import http
from django.core.exceptions import ObjectDoesNotExist
from main.api.serializers import (
    NodeRegisterSerializer,
    NodePingSerializer,
    NodeSerializer,
    JobSerializer,
    JobStatusUpdateSerializer,
    JobAddSerializer
)
from main.entities import NodeEntity, JobEntity
from main.dto import (
    NodeMetadataDto,
    JobStatusUpdateDto,
    JobSpecDto,
)
from app.settings import NODE_REGISTER_TOKEN, JOBS_API_TOKEN
from django.db import transaction


class ApiNodeNotFoundException(Exception):
    pass


def get_node_by_token(request):
    token = str(request.GET.get('token', ''))
    if not token:
        raise ApiNodeNotFoundException('Failed to get token')
    try:
        return NodeEntity.get_node_by_token(token)
    except ObjectDoesNotExist:
        raise ApiNodeNotFoundException('Failed to get node by token')


class NodeRegisterViewSet(APIView):
    def _check_token(self, request):
        token = str(request.GET.get('token', ''))
        if not token or token != NODE_REGISTER_TOKEN:
            return False

        return True

    def post(self, request):
        if not self._check_token(request):
            return Response({
                'error': 'Wrong Token or missing'
            }, status=status.HTTP_401_UNAUTHORIZED)

        serializer = NodeRegisterSerializer(data=request.data)
        if serializer.is_valid():
            name = serializer.validated_data.pop('name')
            metadata = NodeMetadataDto(
                **serializer.validated_data.pop('metadata')
            )

            node = NodeEntity.register(name, metadata)
            response_serializer = NodeSerializer(node)
            return Response(response_serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class NodePingViewSet(APIView):
    def post(self, request):
        token = str(request.GET.get('token', ''))
        if not token:
            return Response({
                'error': 'Token is missing'
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = NodePingSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        metadata = NodeMetadataDto(
            **serializer.validated_data.pop('metadata')
        )

        node = NodeEntity.ping(token, metadata)
        response_serializer = NodeSerializer(node)
        return Response(response_serializer.data)


class AssignedJobsViewSet(APIView):
    def get(self, request: http.HttpRequest):
        try:
            node = get_node_by_token(request)
        except ApiNodeNotFoundException as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

        jobs = NodeEntity.get_assigned_jobs(node)

        serializer = JobSerializer(jobs, many=True)
        return Response(serializer.data)


class JobsStatusUpdateViewSet(APIView):
    @transaction.atomic
    def post(self, request):
        try:
            node = get_node_by_token(request)
        except ApiNodeNotFoundException as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

        validated_data = []
        for data in request.data:
            serializer = JobStatusUpdateSerializer(data=data)

            if not serializer.is_valid():
                return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )

            validated_data.append(serializer.validated_data)

        results = []
        for data in validated_data:
            dto = JobStatusUpdateDto(**data)
            results.append(JobEntity.process_status_update(node, dto))

        serializer = JobSerializer(results, many=True)
        return Response(serializer.data)


class JobViewSet(viewsets.GenericViewSet,
                 mixins.ListModelMixin,
                 mixins.RetrieveModelMixin):
    queryset = JobEntity.get_queryset().order_by('-pk')
    serializer_class = JobSerializer

    def _check_token(self, request):
        if request.user.is_authenticated:
            return True

        token = str(request.GET.get('token', ''))
        if not token or token != JOBS_API_TOKEN:
            return False

        return True

    def post(self, request):
        if not self._check_token(request):
            return Response({
                'error': 'Wrong Token or missing'
            }, status=status.HTTP_401_UNAUTHORIZED)

        serializer = JobAddSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        name = serializer.validated_data.pop('name')
        spec = JobSpecDto(**serializer.validated_data.pop('spec'))

        job = JobEntity.add(name, spec)
        response_serializer = JobSerializer(job)
        return Response(response_serializer.data)

    def retrieve(self, request, *args, **kwargs):
        if not self._check_token(request):
            return Response({
                'error': 'Wrong Token or missing'
            }, status=status.HTTP_401_UNAUTHORIZED)

        return super().retrieve(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        if not self._check_token(request):
            return Response({
                'error': 'Wrong Token or missing'
            }, status=status.HTTP_401_UNAUTHORIZED)

        return super().list(request, *args, **kwargs)

    def cancel(self, request, *args, **kwargs):
        if not self._check_token(request):
            return Response({
                'error': 'Wrong Token or missing'
            }, status=status.HTTP_401_UNAUTHORIZED)

        job = self.get_object()
        JobEntity.cancel(job)

        return Response({
            'message': 'Job canceled'
        })

    def get_object(self):
        uuid = self.kwargs['uuid']
        try:
            return JobEntity.find_by_uuid(uuid)
        except ObjectDoesNotExist:
            raise http.Http404()
