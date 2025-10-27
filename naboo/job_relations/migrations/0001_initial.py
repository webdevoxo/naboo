"""
Initial migration for job_relations app
Note: Models use managed=False, so no tables will be created
"""
from django.db import migrations


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        # No operations needed - all models use managed=False
        # They reference existing tables in naboo_staging and flowr_db
    ]

