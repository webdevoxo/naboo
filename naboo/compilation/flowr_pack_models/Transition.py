from django.db import models
from .Comment import Comment

class Transition(models.Model):
    comment = models.ForeignKey(Comment, on_delete=models.PROTECT)
    transition_type = models.CharField(max_length=50)
    from_field = models.CharField(db_column='from', max_length=50)
    to = models.CharField(max_length=50)
    rel = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'transition'

    @staticmethod
    def get_transit(comment_id):
        return Transition.objects.filter(comment_id=comment_id)
