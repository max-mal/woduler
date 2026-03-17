from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework import mixins
from rest_framework.response import Response
from rest_framework import status, permissions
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
from django.db import transaction
from main.api.permissions import CanAccessJobsApi, CanRegisterNode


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

    permission_classes = [CanRegisterNode]

    def post(self, request):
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

    queryset = JobEntity.get_queryset().order_by('-pk')[:5]
    serializer_class = JobSerializer
    permission_classes = [CanAccessJobsApi]

    def post(self, request):
        serializer = JobAddSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        name = serializer.validated_data.pop('name')
        spec = JobSpecDto(**serializer.validated_data.pop('spec'))
        max_attempts = serializer.validated_data.pop('max_attempts')
        retry_wait_seconds = serializer.validated_data.pop('retry_wait_seconds')

        job = JobEntity.add(name, spec, max_attempts, retry_wait_seconds)
        response_serializer = JobSerializer(job)
        return Response(response_serializer.data)

    def cancel(self, request, *args, **kwargs):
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
