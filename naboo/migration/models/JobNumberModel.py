from django.db import models


def get_number():
    j = JobNumber.objects.last()
    
    if j is None:
        return '0000001MAU'
    
    next_num = int( j.number.rstrip('MAU') ) + 1
    return '{num:07d}MAU'.format(num=next_num)
    
# Table created in FlowR DB - NOT USED HERE!
class JobNumber(models.Model):
    number = models.CharField(max_length=10, unique=True)
    input_file_name = models.CharField(max_length=255, default=None,
                                       unique=True)
    to_generate = models.BooleanField(default=1)
    generated_once = models.BooleanField(default=0)
    flowr_job_created = models.BooleanField(default=0)
    
    def __str__(self):
        return self.number