from django.db import models


class Client(models.Model):
    name = models.CharField(max_length=100)
    shortname = models.CharField(max_length=50, blank=True, null=True)
    state = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'client'

    @staticmethod
    def get_clients():
        clients = Client.objects.only('name').using('flowrpack')\
                     .all().values_list('name', 'name').distinct()

        return clients
