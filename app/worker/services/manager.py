from main.dto import NodeMetadataDto, JobStatusUpdateDto
from main.models import Job
from typing import List
import requests
from worker.entities import WorkerEntity
from app.settings import NODE_REGISTER_TOKEN


class ManagerService:
    def __init__(self, url, token=None) -> None:
        self.url = url
        self.token = token

    def register(self) -> str:
        response = requests.post(
            f'{self.url}/node/register',
            params={'token': NODE_REGISTER_TOKEN},
            json={
                'name': WorkerEntity.get_hostname(),
                'metadata': WorkerEntity.get_metadata().dict(),
            }
        )
        response.raise_for_status()

        json = response.json()
        self.token = json['token']

        return self.token

    def ping(self) -> str:
        response = requests.post(
            f'{self.url}/node/ping',
            params={'token': self.token},
            json={
                'metadata': WorkerEntity.get_metadata().dict(),
            }
        )
        response.raise_for_status()

        json = response.json()
        return json

    def jobs(self) -> List[Job]:
        response = requests.get(
            f'{self.url}/node/jobs',
            params={'token': self.token}
        )
        response.raise_for_status()

        json = response.json()
        return [Job(
            uuid=item['uuid'],
            name=item['name'],
            spec=item['spec'],
            status=item['status'],
        ) for item in json]

    def send_job_statuses(self, statuses: List[JobStatusUpdateDto]):
        response = requests.post(
            f'{self.url}/node/jobs/update',
            params={'token': self.token},
            json=[update.dict() for update in statuses]
        )
        response.raise_for_status()

        return response.json()
