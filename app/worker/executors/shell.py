from io import TextIOWrapper
from typing import Dict, Optional
from main.dto.job_spec import JobSpecDto
from main.models import Job
from pathlib import Path
import subprocess
import threading
import os
import shutil
import base64
import time


class ShellExecutor:
    def __init__(self, manager):
        self.JOB_CONCURRENCY = int(
            os.environ.get('WORKER_SHELL_CONCURRENCY', "10")
        )
        self.SEND_LOG_EVERY_S = 5
        self.run_dir = os.environ.get(
            'WORKER_SHELL_RUNDIR', '/tmp/woduler__shell'
        )
        self.manager = manager
        self.running = 0
        self.lock = threading.Lock()
        self.jobs: Dict[str, subprocess.Popen] = {}

    def can_execute(self, job: Job):
        return self.running < self.JOB_CONCURRENCY

    def execute(self, job: Job):
        self.running += 1
        threading.Thread(target=self.run_job, args=(job,)).start()

    def get_env_vars(self, spec: JobSpecDto):
        env = os.environ.copy()
        for key in spec.env.keys():
            env[key] = spec.env[key]

        return env

    def get_workdir(self, job_uuid: str, spec: JobSpecDto):
        if spec.workdir is not None:
            return spec.workdir

        return self.run_dir + f'/{job_uuid}'

    def create_dir(self, path: str):
        Path(path).mkdir(parents=True, exist_ok=True)

    def delete_workdir(self, path: str, spec: JobSpecDto):
        if spec.workdir is None:
            shutil.rmtree(path)

    def place_files(self, workdir: str, spec: JobSpecDto):
        for file_path in spec.files.keys():
            file_dir = os.path.dirname(file_path)
            self.create_dir(f'{workdir}/{file_dir}')

            full_path = f'{workdir}/{file_path}'
            with open(full_path, 'wb') as f:
                f.write(base64.b64decode(spec.files[file_path]))

    def run_job(self, job: Job):
        log_filename = ''
        log_file: Optional[TextIOWrapper] = None

        try:
            spec = JobSpecDto(**job.spec)
            sargs = [spec.command] + spec.args

            workdir = self.get_workdir(job.uuid, spec)
            self.create_dir(workdir)
            self.place_files(workdir, spec)

            log_filename = f'logs/{job.uuid}.log'
            log_file = open(log_filename, mode='w')

            process = subprocess.Popen(
                args=sargs,
                stderr=subprocess.STDOUT,
                # stdout=subprocess.PIPE,
                stdout=log_file,
                env=self.get_env_vars(spec),
                cwd=workdir,
            )

            self.jobs[job.uuid] = process
            self.report_started(job)

            process_output = ''
            lastsend = time.time()

            while True:
                if process.poll() is not None:
                    break

                # Process still running
                time.sleep(0.1)

                if time.time() - lastsend > self.SEND_LOG_EVERY_S:
                    with open(log_filename, mode='r') as f:
                        output = f.read()

                    if output == process_output:
                        continue

                    process_output = output

                    try:
                        self.report_running(job, process_output)
                    except Exception as e:
                        print('Failed to report log', e)

                    lastsend = time.time()

            process.poll()

            with open(log_filename, mode='r') as f:
                process_output = f.read()

            exitcode = process.returncode

            self.report_finished(job, process_output, exitcode)
            self.delete_workdir(workdir, spec)

        except Exception as e:
            print('Exception:', e)
            self.report_failed(job, str(e))
        finally:
            if self.jobs.get(job.uuid):
                del self.jobs[job.uuid]

            if log_file is not None:
                log_file.close()

            if log_filename:
                Path(log_filename).unlink(missing_ok=True)

        with self.lock:
            self.running -= 1

    def cancel_job(self, job: Job):
        if not self.jobs.get(job.uuid):
            return

        print('SHELL KILL', job.uuid)
        self.jobs[job.uuid].kill()
        print('SHELL KILLED', job.uuid)

    def report_finished(self, job: Job, log: str, exit_code: int):
        print('FINISHED', job.uuid, exit_code)

        self.manager.on_job_event(
            event=self.manager.WORKER_JOB_FINISHED,
            job=job,
            log=log,
            exit_code=exit_code
        )

    def report_running(self, job: Job, log: str):
        print('RUNNING', job.uuid)

        self.manager.on_job_event(
            event=self.manager.WORKER_JOB_RUNNING,
            job=job,
            log=log,
        )

    def report_started(self, job: Job):
        print('STARTED', job.uuid)
        self.manager.on_job_event(
            event=self.manager.WORKER_JOB_STARTED,
            job=job,
        )

    def report_failed(self, job: Job, log: str):
        print('EXECUTOR_FAILURE', job.uuid)
        self.manager.on_job_event(
            event=self.manager.WORKER_JOB_EXECUTOR_FAILURE,
            job=job,
            log=log,
        )
