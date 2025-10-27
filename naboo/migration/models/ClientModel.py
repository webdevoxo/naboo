from django.db import models


class Client(models.Model):
    name = models.CharField(max_length=255, unique=True)
    path = models.TextField(default=None, null=True)
    
    def __str__(self):
        return self.name