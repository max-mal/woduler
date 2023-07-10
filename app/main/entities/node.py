from datetime import timedelta
from main.models import Node, Job
from main.dto import NodeMetadataDto, JobSpecDto
from django.core.cache import cache
from django.utils import timezone
from main.helpers import generate_token
from .job import JobEntity


class NodeEntity:
    NODE_MAX_INACTIVE_TIME_SEC = 120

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
        cls._forget_node_resources_cached(node)
        cls.set_node_active(node)

    @classmethod
    def get_node_resources(cls, node: Node):
        node_cpu, node_mem = cls._get_node_resources_cached(node)
        if node_cpu is None or node_mem is None:
            node_cpu, node_mem = cls._get_node_resources(node)
            cls._cache_node_resources(node, node_cpu, node_mem)

        return (node_cpu, node_mem)

    @classmethod
    def _get_node_resources_cached(cls, node: Node):
        node_mem = cache.get(f'{node.name}_memory')
        node_cpu = cache.get(f'{node.name}_cpu')

        return (node_cpu, node_mem)

    @classmethod
    def _forget_node_resources_cached(cls, node: Node):
        cache.delete(f'{node.name}_memory')
        cache.delete(f'{node.name}_cpu')

    @classmethod
    def _get_node_resources(cls, node: Node):
        metadata = NodeMetadataDto(**node.metadata)
        node_mem = metadata.annotations.get('memory_total_mb', 0)
        node_cpu = metadata.annotations.get('cpu_count', 0)

        assigned_jobs = NodeEntity.get_assigned_jobs(node)
        for job in assigned_jobs:
            job_spec = JobSpecDto(**job.spec)
            node_mem -= job_spec.requests.get('memory', 0)
            node_cpu -= job_spec.requests.get('cpu', 0)

        return (node_cpu, node_mem)

    @classmethod
    def _cache_node_resources(cls, node: Node, node_cpu: int, node_mem: int):
        cache.set(f'{node.name}_memory', node_mem, timeout=300)
        cache.set(f'{node.name}_cpu', node_cpu, timeout=300)

    @classmethod
    def get_assigned_jobs(cls, node: Node):
        return Job.objects.filter(
            node=node, status__in=[Job.STATUS_SCHEDULED, Job.STATUS_RUNNING, Job.STATUS_CANCEL_REQUESTED]
        )

    @classmethod
    def get_node_by_token(cls, token: str):
        return Node.objects.get(token=token)

    @classmethod
    def set_node_active(cls, node: Node):
        if node.is_active:
            return

        node.is_active = True
        node.save()

    @classmethod
    def set_node_inactive(cls, node: Node):
        node.is_active = False
        node.save()

    @classmethod
    def set_inactive_nodes(cls):
        threshold_date = timezone.now() - timedelta(
            seconds=cls.NODE_MAX_INACTIVE_TIME_SEC
        )
        nodes = Node.objects.filter(
            is_active=True,
            last_seen_at__lte=threshold_date
        )

        for node in nodes:
            cls.set_node_inactive(node)
            jobs = cls.get_assigned_jobs(node)
            for job in jobs:
                if job.status == Job.STATUS_SCHEDULED or \
                        job.status == Job.STATUS_STUCK:
                    JobEntity.unassign_node(job)
