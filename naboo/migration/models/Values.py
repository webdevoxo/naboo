from django.db import models
from . import SettingsTable, JobNumber



class Values(models.Model):
    settings = models.ForeignKey(SettingsTable, on_delete=models.PROTECT)
    job = models.ForeignKey(JobNumber, default=None, on_delete=models.PROTECT)
    value = models.CharField(max_length=255)
    updated = models.DateTimeField()
    
    class Meta:
        verbose_name_plural = 'Values'
        
    def __str__(self):
        if self.value is not None:
            return self.value
        else:
            return '-'