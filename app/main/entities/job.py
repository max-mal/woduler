from typing import Optional
from main.dto import NodeMetadataDto
from main.models import Job, Node
from main.dto import JobSpecDto, JobStatusUpdateDto
from django.utils import timezone
from main.helpers import JobNodeFitChecker
from django.db import transaction, models


class JobEntity:
    @classmethod
    def add(cls, name: str, spec: JobSpecDto, max_attempts: int = 1, retry_wait_seconds: int = 0):
        job = Job(
            name=name,
            spec=spec.dict(),
            status=Job.STATUS_SCHEDULED,
            created_at=timezone.now(),
            scheduled_at=timezone.now(),
            attempt=1,
            max_attempts=max_attempts,
            retry_wait_seconds=retry_wait_seconds,
        )

        job.save()
        cls._on_job_add(job)

        return job

    @classmethod
    def cancel(cls, job: Job):
        if job.status == Job.STATUS_RUNNING:
            job.status = Job.STATUS_CANCEL_REQUESTED
        else:
            job.status = Job.STATUS_CANCELED

        job.save()

    @classmethod
    def _on_job_add(cls, job: Job):
        cls.assign_node(job)

    @classmethod
    def assign_nodes(cls):
        with transaction.atomic():
            now = timezone.now()
            jobs = Job.objects.filter(
                node=None,
                status__in=[
                    Job.STATUS_SCHEDULED,
                    Job.STATUS_STUCK,
                ]
            ).filter(
                models.Q(scheduled_at__isnull=True) | models.Q(scheduled_at__lte=now)
            )

            for job in jobs:
                cls.assign_node(job)

    @classmethod
    def _is_node_fits_spec(
        cls,
        spec: JobSpecDto,
        metadata: NodeMetadataDto
    ) -> bool:
        return JobNodeFitChecker(spec, metadata).check()

    @classmethod
    def _is_node_complies_requests_spec(cls, node: Node, spec: JobSpecDto):
        req_mem = spec.requests.get('memory', 0)
        req_cpu = spec.requests.get('cpu', 0)

        if req_mem == 0 and req_cpu == 0:
            return True

        from .node import NodeEntity
        node_cpu, node_mem = NodeEntity.get_node_resources(node)

        return node_mem > req_mem and node_cpu >= req_cpu

    @classmethod
    def find_node(cls, job: Job) -> Optional[Node]:
        nodes = Node.objects.filter(is_active=True)
        for node in nodes:
            metadata = NodeMetadataDto(**node.metadata)
            spec = JobSpecDto(**job.spec)
            if not cls._is_node_available_concurrency(node):
                continue

            if cls._is_node_fits_spec(spec, metadata) and \
                    cls._is_node_complies_requests_spec(node, spec):
                return node

        return None

    @classmethod
    def _is_node_available_concurrency(cls, node: Node):
        from .node import NodeEntity
        metadata = NodeMetadataDto(**node.metadata)
        node_concurrency = metadata.annotations.get('shell_concurrency', 1)

        if NodeEntity.get_assigned_jobs(node).count() >= node_concurrency:
            return False

        return True

    @classmethod
    def _set_job_stuck(cls, job: Job):
        job.status = Job.STATUS_STUCK
        job.save()

    @classmethod
    def _set_job_node(cls, job: Job, node: Node):
        job.node = node
        job.status = Job.STATUS_SCHEDULED
        job.save()

        cls._on_node_assigned(job)

    @classmethod
    def get_queryset(cls):
        return Job.objects.all()

    @classmethod
    def find_by_uuid(cls, uuid: str):
        return Job.objects.get(uuid=uuid)

    @classmethod
    def assign_node(cls, job: Job):
        node = cls.find_node(job)
        if node is None:
            return cls._set_job_stuck(job)

        return cls._set_job_node(job, node)

    @classmethod
    def unassign_node(cls, job: Job):
        job.node = None
        job.save()

    @classmethod
    def _on_status_changed(cls, job: Job, old, new):
        from .node import NodeEntity
        NodeEntity._forget_node_resources_cached(job.node)

    @classmethod
    def _on_node_assigned(cls, job: Job):
        from .node import NodeEntity
        NodeEntity._forget_node_resources_cached(job.node)

    @classmethod
    def _handle_retry(cls, job: Job):
        if job.attempt >= job.max_attempts:
            return

        job.attempt += 1
        job.status = Job.STATUS_SCHEDULED
        job.started_at = None
        job.finished_at = None
        job.exit_code = None
        job.log = None
        job.node = None
        
        if job.retry_wait_seconds > 0:
            from datetime import timedelta
            job.scheduled_at = timezone.now() + timedelta(seconds=job.retry_wait_seconds)
        else:
            job.scheduled_at = timezone.now()
        
        job.save()

    @classmethod
    def process_status_update(cls, node: Node, status_update: JobStatusUpdateDto):
        job = Job.objects.get(
            node=node,
            uuid=status_update.uuid,
            status__in=[Job.STATUS_SCHEDULED, Job.STATUS_RUNNING, Job.STATUS_CANCEL_REQUESTED],
        )

        old_status = job.status

        print('STATUS UPDATE', old_status, ' => ', status_update.status)

        # STATUS_SCHEDULED => STATUS_RUNNING
        if job.status == Job.STATUS_SCHEDULED and \
                status_update.status == Job.STATUS_RUNNING:
            job.started_at = timezone.now()
            job.status = Job.STATUS_RUNNING

        # STATUS_RUNNING => STATUS_DONE
        elif job.status == Job.STATUS_RUNNING and \
                status_update.status == Job.STATUS_DONE:
            job.finished_at = timezone.now()

            if status_update.exit_code == 0:
                job.status = Job.STATUS_DONE
            else:
                job.status = Job.STATUS_FAILED

        # STATUS_CANCEL_REQUESTED => STATUS_DONE
        elif status_update.status == Job.STATUS_DONE and \
                job.status == Job.STATUS_CANCEL_REQUESTED:
            job.status = Job.STATUS_CANCELED
            job.finished_at = timezone.now()

        # STATUS_SCHEDULED|STATUS_RUNNING => STATUS_WORKER_FAILED
        elif status_update.status == Job.STATUS_WORKER_FAILED:
            job.status = Job.STATUS_WORKER_FAILED

        if status_update.log is not None:
            job.log = status_update.log

        if status_update.exit_code is not None:
            job.exit_code = status_update.exit_code

        job.save()
        
        if old_status != job.status:
            cls._on_status_changed(job, old_status, job.status)
            
        if job.status in [Job.STATUS_FAILED, Job.STATUS_WORKER_FAILED]:
            cls._handle_retry(job)

        return job
