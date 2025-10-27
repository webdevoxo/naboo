from django.core.management.base import BaseCommand


class UpdateLogs(BaseCommand):
    help = "Updates jobs on Jobs model with data in JobLogs"


