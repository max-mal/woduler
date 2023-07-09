import time
from django.core.management.base import BaseCommand, CommandError
from main.entities import NodeEntity, JobEntity


class Command(BaseCommand):
    help = "Periodic tasks"

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        while True:
            self.set_inactive_nodes()
            self.process_stuck_jobs()
            time.sleep(20)

    def set_inactive_nodes(self):
        NodeEntity.set_inactive_nodes()

    def process_stuck_jobs(self):
        JobEntity.assign_nodes()
