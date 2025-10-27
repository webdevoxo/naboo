from django.db import models
from .MappingType import MappingType


class InputField(models.Model):
    mapping = models.ForeignKey(MappingType, on_delete=models.PROTECT)
    name = models.CharField(max_length=255, unique=True)
    
    def __str__(self):
        return self.mapping.name + '-' + self.name