from collections import OrderedDict
from typing import Optional
import time
import os
from main.dto.job_status_update import JobStatusUpdateDto
from main.models import Job
from worker.services import ManagerService
from worker.executors.shell import ShellExecutor
import requests


class Runner:
    JOBS_FETCH_INTERVAL = 5

    def __init__(self) -> None:
        self.running_jobs = OrderedDict()
        self.pending_jobs = OrderedDict()

        url = os.environ.get('WORKER_MANAGER_URL', 'http://127.0.0.1:9000/api')

        self.manager_service = ManagerService(url=url)
        self.shell_executor = ShellExecutor(self)

        self.manager_service.register()

    def run(self):
        print('Runner started')
        while True:
            try:
                self.main_loop()
            except KeyboardInterrupt:
                exit(0)

    def main_loop(self):
        try:
            self.send_ping()
            self.request_jobs()
        except requests.exceptions.RequestException as e:
            print(e)

        self.process_pending_jobs()
        time.sleep(self.JOBS_FETCH_INTERVAL)

    def send_ping(self):
        self.manager_service.ping()

    def request_jobs(self):
        jobs = self.manager_service.jobs()
        for job in jobs:
            self.add_job(job)

    def add_job(self, job):
        if self.running_jobs.get(job.uuid):
            if job.status == Job.STATUS_CANCEL_REQUESTED:
                print('CANCEL_REQ', job.uuid)
                self.get_executor(job).cancel_job(job)
            return

        # Mark running job as failed
        # if job.status == running, but runner is not running it
        if job.status == Job.STATUS_RUNNING and not \
                self.running_jobs.get(job.uuid):
            self.set_job_failed(job)
            return

        if job.status == Job.STATUS_SCHEDULED:
            self.pending_jobs[job.uuid] = job
            print('NEW JOB', job.uuid)

    def process_pending_jobs(self):
        started_uuids = []
        for uuid in self.pending_jobs:
            job = self.pending_jobs[uuid]

            executor = self.get_executor(job)
            if executor.can_execute(job):
                self.run_job(executor, job)
                started_uuids.append(uuid)

        for uuid in started_uuids:
            del self.pending_jobs[uuid]

    def run_job(self, executor, job: Job):
        executor.execute(job)
        self.running_jobs[job.uuid] = job

    def get_executor(self, job: Job):
        return self.shell_executor  # TODO

    def set_job_failed(self, job: Job):
        self.manager_service.send_job_statuses([
            JobStatusUpdateDto(
                uuid=job.uuid,
                status=Job.STATUS_WORKER_FAILED
            )
        ])

    WORKER_JOB_STARTED = 0
    WORKER_JOB_RUNNING = 1
    WORKER_JOB_FINISHED = 2
    WORKER_JOB_EXECUTOR_FAILURE = 3

    def on_job_event(
        self,
        event: int,
        job: Job,
        log: Optional[str] = None,
        exit_code: Optional[int] = None
    ):
        if event == self.WORKER_JOB_STARTED:
            self.manager_service.send_job_statuses([
                JobStatusUpdateDto(
                    uuid=job.uuid,
                    status=Job.STATUS_RUNNING
                )
            ])

        elif event == self.WORKER_JOB_RUNNING:
            self.manager_service.send_job_statuses([
                JobStatusUpdateDto(
                    uuid=job.uuid,
                    status=Job.STATUS_RUNNING,
                    log=log,
                )
            ])

        elif event == self.WORKER_JOB_FINISHED:
            self.manager_service.send_job_statuses([
                JobStatusUpdateDto(
                    uuid=job.uuid,
                    status=Job.STATUS_DONE,
                    log=log,
                    exit_code=exit_code,
                )
            ])
            del self.running_jobs[job.uuid]
        elif event == self.WORKER_JOB_EXECUTOR_FAILURE:
            self.manager_service.send_job_statuses([
                JobStatusUpdateDto(
                    uuid=job.uuid,
                    status=Job.STATUS_WORKER_FAILED,
                    log=log,
                    exit_code=500,
                )
            ])
            del self.running_jobs[job.uuid]
