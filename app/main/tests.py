from copy import deepcopy
from django.test import TestCase
from main.entities import NodeEntity, JobEntity
from main.dto import NodeMetadataDto, JobSpecDto
from main.models import Job
from main.helpers import JobNodeFitChecker

job_spec = JobSpecDto(
    type=JobSpecDto.TYPE_NODE,
    requirements={
        'tags__contains': 'linux',
        'annotations.cpu_count__gt': 2,
    },
    command='cat',
    args=['/proc/cpuinfo']
)

node_metadata = NodeMetadataDto(
    tags=['linux', 'testsuite'],
    annotations={
        'cpu_count': 2,
        'free_memory_mb': 1024,
        'free_disk_space_mb': 900000,
    }
)


class NodeRegisterTestCase(TestCase):
    def test_node_register(self):
        node = NodeEntity.register(
            name='test',
            metadata=node_metadata,
        )

        self.assertIsNotNone(node.pk)
        self.assertEqual(node.name, 'test')
        self.assertIn('testsuite', node.metadata['tags'])


class JobAddTestCase(TestCase):
    def setUp(self):
        NodeEntity.register(
            name='test_node',
            metadata=node_metadata,
        )

    def test_job_add(self):
        job = JobEntity.add(
            name='test-job',
            spec=job_spec,
        )

        self.assertIsNotNone(job.pk)
        self.assertEqual(job.status, Job.STATUS_SCHEDULED)
        self.assertEqual(job.spec['command'], 'cat')

        job = Job.objects.first()
        self.assertIsNotNone(job)

        self._test_job_stuck(job)
        self._test_job_assigned()

    def _test_job_stuck(self, job):
        JobEntity.assign_node(job)
        self.assertEqual(job.status, Job.STATUS_STUCK)

    def _test_job_assigned(self):
        job_spec1 = deepcopy(job_spec)
        job_spec1.requirements['annotations.cpu_count__gt'] = 1

        job = JobEntity.add(
            name='test-job1',
            spec=job_spec1,
        )
        JobEntity.assign_node(job)
        self.assertEqual(job.status, Job.STATUS_SCHEDULED)
        self.assertEqual(job.node.name, 'test_node')


class JobNodeFitCheckerTestCase(TestCase):
    def test_node_fit_checker(self):
        result = JobNodeFitChecker(
            spec=job_spec,
            metadata=node_metadata,
        ).check()
        self.assertFalse(result)

        job_spec1 = JobSpecDto(
            type=JobSpecDto.TYPE_NODE,
            requirements={
                'tags__ncontains': 'windows',
                'annotations.cpu_count': 2,
            },
            command='cat',
            args=['/proc/cpuinfo']
        )

        result = JobNodeFitChecker(
            spec=job_spec1,
            metadata=node_metadata,
        ).check()
        self.assertTrue(result)

        job_spec2 = JobSpecDto(
            type=JobSpecDto.TYPE_NODE,
            requirements={
                'or': {
                    'tags__contains': 'windows',
                    'tags__contains': 'linux',
                }
            },
            command='cat',
            args=['/proc/cpuinfo']
        )

        result = JobNodeFitChecker(
            spec=job_spec2,
            metadata=node_metadata,
        ).check()
        self.assertTrue(result)

        job_spec3 = JobSpecDto(
            type=JobSpecDto.TYPE_NODE,
            requirements={
                'or': {
                    'tags__contains': 'windows',
                    'tags__contains': 'macos',
                }
            },
            command='cat',
            args=['/proc/cpuinfo']
        )

        result = JobNodeFitChecker(
            spec=job_spec3,
            metadata=node_metadata,
        ).check()
        self.assertFalse(result)

        job_spec4 = JobSpecDto(
            type=JobSpecDto.TYPE_NODE,
            requirements={
                'or': {
                    'tags__contains': 'windows',
                    'and': {
                        'annotations.cpu_count': 2,
                        'annotations.free_memory_mb': 1024,
                    }
                }
            },
            command='cat',
            args=['/proc/cpuinfo']
        )

        result = JobNodeFitChecker(
            spec=job_spec4,
            metadata=node_metadata,
        ).check()
        self.assertTrue(result)
