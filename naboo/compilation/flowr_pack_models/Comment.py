from django.db import models
from .Task import Task
from .Users import Users

class Comment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.PROTECT)
    user = models.ForeignKey(Users, on_delete=models.PROTECT)
    modified = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'comment'

    @staticmethod
    def get_task(user_id, modified):
        """
        Fetches job_id of current log

        :param user_id: integer
        :param modified: date
        :return comment object
        """

        #  One user cannot end two tasks at the same time.
        row = Comment.objects.only('id')\
                             .filter(user_id=user_id)\
                             .filter(modified__startswith=modified)\
                             .prefetch_related('task')\
                             .prefetch_related('user')\
                             .prefetch_related('task__job')\
                             .using('flowrpack').first()
        return row

    @staticmethod
    def checking():
        print("checked")