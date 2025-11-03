"""
Models for cross-database job relations between naboo_staging and flowr_db
"""
import os
import pymysql
from django.db import models, connections
from django.contrib.auth.models import User


class FlowrJobManager(models.Manager):
    """Custom manager for flowr_db.job table"""
    
    def get_queryset(self):
        """Override to use flowr_db connection"""
        return super().get_queryset().using('flowr_db')


class FlowrJob(models.Model):
    """Model representing flowr_db.job table"""
    
    id = models.IntegerField(primary_key=True)
    creator = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=255, null=True, blank=True)
    state = models.BooleanField(null=True, blank=True)
    name = models.CharField(max_length=500, null=True, blank=True)
    job_number = models.CharField(max_length=50, null=True, blank=True)
    created = models.DateField(null=True, blank=True)
    modified = models.DateTimeField(null=True, blank=True)
    
    objects = FlowrJobManager()
    
    class Meta:
        managed = False
        db_table = 'job'
        app_label = 'job_relations'
        verbose_name = 'Flowr Job'
        verbose_name_plural = 'Flowr Jobs'
    
    def __str__(self):
        return f"{self.job_number} - {self.name}"


class JobRelationManager(models.Manager):
    """Custom manager for cross-database job operations"""
    
    def _get_flowr_connection(self):
        """Get direct PyMySQL connection to flowr_db (supports MariaDB 10.0+)"""
        try:
            return pymysql.connect(
                host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
                port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
                user=os.environ.get('FLOWR_DB_USER', ''),
                password=os.environ.get('FLOWR_DB_PASSWORD', ''),
                database=os.environ.get('FLOWR_DB_NAME', ''),
                charset='utf8mb4',
            )
        except Exception as e:
            print(f"Error connecting to flowr_db: {e}")
            return None
    
    def get_flowr_job(self, flowr_job_id):
        """Get flowr job data by ID using direct PyMySQL connection"""
        if not flowr_job_id:
            return None
        
        connection = self._get_flowr_connection()
        if not connection:
            return None
        
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT id, creator, status, state, name, job_number, created, modified
                FROM job 
                WHERE id = %s
            """, [flowr_job_id])
            row = cursor.fetchone()
            cursor.close()
            connection.close()
            
            if row:
                return {
                    'id': row[0],
                    'creator': row[1],
                    'status': row[2],
                    'state': row[3],
                    'name': row[4],
                    'job_number': row[5],
                    'created': row[6],
                    'modified': row[7]
                }
        except Exception as e:
            print(f"Error fetching flowr job: {e}")
            if connection:
                connection.close()
        return None


class JobRelation(models.Model):
    """Model representing local Jobs table with cross-database relationship"""
    
    id = models.AutoField(primary_key=True)
    CLIENT = models.TextField(null=True, blank=True)
    PROJECT = models.TextField(null=True, blank=True)
    NUMBER = models.CharField(max_length=255, null=True, blank=True)
    TITLE = models.TextField(null=True, blank=True)
    active = models.BooleanField(null=True, blank=True)
    idx = models.CharField(max_length=200, blank=True)
    deptid = models.TextField(blank=True, default=0)
    SENT = models.CharField(max_length=1, default=0)
    code_affaire = models.CharField(max_length=255, null=True, default=None, blank=True)
    est_time = models.CharField(max_length=255, null=True, default=None, blank=True)
    quote_issuer = models.CharField(blank=True, null=True, default=None, max_length=255)
    flowr_job_id = models.IntegerField(null=True, blank=True, 
                                       help_text="ID from flowr_db.job table")
    flowr_user_id = models.IntegerField(null=True, blank=True,
                                        help_text="Creator ID from flowr_db.users table")
    job_updated_at = models.DateTimeField(auto_now=True)
    billable = models.BooleanField(default=True)
    
    objects = JobRelationManager()
    
    class Meta:
        db_table = 'Jobs'
        verbose_name = 'Job Relation'
        verbose_name_plural = 'Job Relations'
        ordering = ['NUMBER']
    
    def __str__(self):
        return f"{self.NUMBER} - {self.CLIENT}"
    
    @property
    def flowr_job(self):
        """Get related flowr job data"""
        if self.flowr_job_id:
            return JobRelation.objects.get_flowr_job(self.flowr_job_id)
        return None
    
    @property
    def is_flowr_active(self):
        """Check if related flowr job is active"""
        flowr_data = self.flowr_job
        return flowr_data and flowr_data.get('state') == 1
    
    def get_flowr_creator_info(self):
        """Get creator information from flowr_db users table using direct PyMySQL connection"""
        flowr_data = self.flowr_job
        if not flowr_data or not flowr_data.get('creator'):
            return None
        
        connection = JobRelation.objects._get_flowr_connection()
        if not connection:
            return None
        
        try:
            cursor = connection.cursor()
            cursor.execute("""
                SELECT id, username, client_id 
                FROM users 
                WHERE id = %s
            """, [flowr_data['creator']])
            row = cursor.fetchone()
            cursor.close()
            connection.close()
            
            if row:
                return {
                    'id': row[0],
                    'username': row[1],
                    'client_id': row[2]
                }
        except Exception as e:
            print(f"Error fetching creator info: {e}")
            if connection:
                connection.close()
        return None
    
    def get_django_owner_info(self):
        """Get Django owner information via user mapping"""
        flowr_creator = self.get_flowr_creator_info()
        if not flowr_creator:
            return None
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("""
                    SELECT django_user_id, flowr_username 
                    FROM user_mapping 
                    WHERE flowr_user_id = %s
                """, [flowr_creator['id']])
                row = cursor.fetchone()
                if row:
                    django_user_id = row[0]
                    flowr_username = row[1]
                    # Get Django user info
                    cursor.execute("""
                        SELECT id, username, first_name, last_name, email 
                        FROM auth_user 
                        WHERE id = %s
                    """, [django_user_id])
                    user_row = cursor.fetchone()
                    if user_row:
                        return {
                            'id': user_row[0],
                            'username': user_row[1],
                            'first_name': user_row[2],
                            'last_name': user_row[3],
                            'email': user_row[4],
                            'flowr_username': flowr_username
                        }
        except Exception as e:
            print(f"Error fetching Django owner info: {e}")
        return None

