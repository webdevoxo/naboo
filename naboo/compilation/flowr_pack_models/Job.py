from django.db import models
from .Client import Client
from .Project import Project

class Job(models.Model):
    project = models.ForeignKey(Project, on_delete=models.PROTECT)
    client = models.ForeignKey(Client, on_delete=models.PROTECT)
    job_number = models.CharField(max_length=50, blank=True, null=True)
    name = models.CharField(max_length=500, blank=True, null=True)
    reference = models.TextField(blank=True, null=True)
    created = models.DateField()
    modified = models.DateTimeField()
    state = models.IntegerField()
    due_date = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'job'
