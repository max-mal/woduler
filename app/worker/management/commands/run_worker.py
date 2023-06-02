from django.core.management.base import BaseCommand, CommandError
from worker.runner import Runner


class Command(BaseCommand):
    help = "Runs worker"

    def handle(self, *args, **options):
        runner = Runner()
        runner.run()
