from main.models import Node, Job
from main.dto import NodeMetadataDto
from django.utils import timezone
from main.helpers import generate_token
from .job import JobEntity


class NodeEntity:
    @classmethod
    def register(cls, name: str, metadata: NodeMetadataDto):
        node, _ = Node.objects.update_or_create(
            name=name,
            defaults={
                "metadata": metadata.dict(),
                "token": generate_token(),
                "registered_at": timezone.now(),
                "last_seen_at": timezone.now(),
            },
        )

        return node

    @classmethod
    def ping(cls, token: str, metadata: NodeMetadataDto):
        node = cls.get_node_by_token(token)
        node.metadata = metadata.dict()
        node.last_seen_at = timezone.now()
        node.save()

        cls._on_node_ping(node)

        return node

    @classmethod
    def _on_node_ping(cls, node: Node):
        JobEntity.assign_nodes()

    @classmethod
    def get_assigned_jobs(cls, node: Node):
        return Job.objects.filter(
            node=node, status__in=[Job.STATUS_SCHEDULED, Job.STATUS_RUNNING]
        )

    @classmethod
    def get_node_by_token(cls, token: str):
        return Node.objects.get(token=token)
