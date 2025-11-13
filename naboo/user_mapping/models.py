from django.db import models
from django.contrib.auth.models import User


class UserMapping(models.Model):
    """
    Modèle pour mapper les utilisateurs Django avec les utilisateurs flowr.
    Cette table permet de créer une relation réversible sans modifier le modèle User.
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='flowr_mapping',
        verbose_name='Django User',
        db_column='django_user_id'  # ← Database column is django_user_id
    )
    flowr_user_id = models.IntegerField(
        verbose_name='Flowr User ID',
        help_text='ID de l\'utilisateur dans flowr'
    )
    flowr_username = models.CharField(
        max_length=255,
        verbose_name='Flowr Username',
        help_text='Username de l\'utilisateur dans flowr'
    )

    class Meta:
        db_table = 'user_mapping'
        verbose_name = 'User Mapping'
        verbose_name_plural = 'User Mappings'
        ordering = ['flowr_user_id']

    def __str__(self):
        return f"{self.user.username} -> flowr:{self.flowr_user_id} ({self.flowr_username})"
