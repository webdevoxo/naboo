from django.db import models


class Users(models.Model):
    username = models.CharField(unique=True, max_length=20)

    def __str__(self):
        return self.username

    class Meta:
        managed = False
        db_table = 'users'
        verbose_name_plural = 'Users'

    @staticmethod
    def get_user_id(username):
        user = Users.objects.filter(username=username).using('flowrpack')\
                    .first()

        if user is None:
            return ''

        return str(user.id)