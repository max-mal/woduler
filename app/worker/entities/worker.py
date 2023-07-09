import os
import platform
import psutil
from main.dto import NodeMetadataDto


class WorkerEntity:
    @classmethod
    def get_tags(cls):
        system = platform.system()  # Linux
        machine = platform.machine()  # x86_64
        tags = [system, machine]

        env_tags = os.environ.get('WORKER_TAGS', '').split(',')
        for tag in env_tags:
            if not tag:
                continue
            tags.append(tag)

        return tags

    @classmethod
    def get_annotations(cls):
        memory = psutil.virtual_memory()
        disk_usage = psutil.disk_usage('/')

        annotations = {
            'hostname': cls.get_hostname(),
            'cpu_count': psutil.cpu_count(),
            'memory_total_mb': memory.total / 1024 / 1024,
            'memory_available_mb': memory.available / 1024 / 1024,
            'disk_free_mb': disk_usage.free / 1024 / 1024,
            'disk_total_mb': disk_usage.total / 1024 / 1024,
            'shell_concurrency': int(
                os.environ.get('WORKER_SHELL_CONCURRENCY', "10")
            )
        }

        for key in os.environ.keys():
            if key.startswith('WORKER_ANNOTATION_'):
                name = key[18:]
                annotations[name] = os.environ.get(key)

        return annotations

    @classmethod
    def get_metadata(cls):
        tags = cls.get_tags()
        annotations = cls.get_annotations()

        return NodeMetadataDto(
            tags=tags,
            annotations=annotations,
        )

    @classmethod
    def get_hostname(cls) -> str:
        return os.uname().nodename
