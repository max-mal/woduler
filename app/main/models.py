from django.db import models
import uuid


class Node(models.Model):
    name = models.CharField(max_length=255, unique=True)
    metadata = models.JSONField()
    token = models.CharField(max_length=255)
    registered_at = models.DateTimeField(auto_created=True)
    last_seen_at = models.DateTimeField()
    is_active = models.BooleanField(default=False, null=False)


class Job(models.Model):
    STATUS_SCHEDULED = 0
    STATUS_RUNNING = 1
    STATUS_DONE = 2
    STATUS_STUCK = 3
    STATUS_CANCEL_REQUESTED = 4
    STATUS_CANCELED = 5
    STATUS_WORKER_FAILED = 6
    STATUS_FAILED = 7

    STATUS_CHOICES = [
        (STATUS_SCHEDULED, 'Scheduled'),
        (STATUS_RUNNING, 'Running'),
        (STATUS_DONE, 'Done'),
        (STATUS_STUCK, 'Stuck'),
        (STATUS_CANCEL_REQUESTED, 'Cacnel Requested'),
        (STATUS_CANCELED, 'Canceled'),
        (STATUS_WORKER_FAILED, 'Failed due to worker error'),
        (STATUS_FAILED, 'Failed'),
    ]
    uuid = models.UUIDField(
        unique=True,
        default=uuid.uuid4,
        editable=False
    )
    name = models.CharField(max_length=255)
    spec = models.JSONField()
    status = models.PositiveSmallIntegerField(choices=STATUS_CHOICES)
    node = models.ForeignKey(
        to='main.Node',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    exit_code = models.IntegerField(null=True, blank=True)
    log = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_created=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    attempt = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=1)
    retry_wait_seconds = models.PositiveSmallIntegerField(default=0)
    scheduled_at = models.DateTimeField(null=True, blank=True)
