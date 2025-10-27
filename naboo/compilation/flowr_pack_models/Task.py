from django.db import models
from .Job import Job

class Task(models.Model):
    task_type = models.CharField(max_length=50)
    job = models.ForeignKey(Job, on_delete=models.PROTECT)
    assignee = models.IntegerField()
    status = models.CharField(max_length=100)
    est_time_prod = models.TimeField(blank=True, null=True)
    est_time_ctrl = models.TimeField(blank=True, null=True)
    est_time_prod_initial = models.TimeField(blank=True, null=True)
    state = models.IntegerField()
    revision = models.IntegerField()
    created = models.DateTimeField()
    modified = models.DateTimeField()


    class Meta:
        managed = False
        db_table = 'task'
