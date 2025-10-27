from django.db import models
from .Client import Client

class Project(models.Model):
    client = models.ForeignKey(Client, on_delete=models.PROTECT)
    name = models.CharField(max_length=500)
    state = models.IntegerField()
    created = models.DateField()
    modified = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'project'
