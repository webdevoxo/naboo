from django.db import models


class DeliverablesType(models.Model):
    name = models.TextField()
    controller = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'deliverables_type'

    @staticmethod
    def get_tasks():
        deliverables_names = DeliverablesType.objects.only('name').all()\
                                             .values_list('name', 'name')\
                                             .distinct().using('flowrpack')
        return deliverables_names
