from django.db import models


class Doc(models.Model):
    title = models.CharField(max_length=500)
    text = models.TextField()

    def __str__(self):
        return self.title