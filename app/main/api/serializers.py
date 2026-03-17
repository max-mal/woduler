from rest_framework import serializers
from main.models import Node, Job


class NodeRegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    metadata = serializers.DictField()


class NodePingSerializer(serializers.Serializer):
    metadata = serializers.DictField()


class NodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Node
        fields = ['name', 'metadata', 'token']


class JobSerializer(serializers.ModelSerializer):
    node = NodeSerializer(read_only=True)

    class Meta:
        model = Job
        fields = [
            'uuid',
            'name',
            'spec',
            'status',
            'node',
            'exit_code',
            'log',
            'created_at',
            'finished_at',
            'attempt',
            'max_attempts',
            'retry_wait_seconds',
            'scheduled_at',
        ]


class JobAddSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    spec = serializers.DictField()
    max_attempts = serializers.IntegerField(min_value=1, default=1)
    retry_wait_seconds = serializers.IntegerField(min_value=0, default=0)


class JobStatusUpdateSerializer(serializers.Serializer):
    uuid = serializers.UUIDField()
    status = serializers.ChoiceField([
        Job.STATUS_RUNNING, Job.STATUS_DONE, Job.STATUS_WORKER_FAILED
    ])
    log = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True
    )
    exit_code = serializers.IntegerField(required=False, allow_null=True)
