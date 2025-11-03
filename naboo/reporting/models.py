from django.db import models, connections
from django.db.models import Q
from django.contrib.auth.models import User
import os
import pymysql


class Joblogs(models.Model):
    idx = models.CharField(primary_key=True, max_length=200)

    deptid = models.ForeignKey(to='Depts', to_field='deptid',
                               db_column='deptid', null=False, on_delete=models.PROTECT)

    costcat = models.CharField(db_column='COSTCAT', max_length=255, blank=True)
    rev = models.TextField(db_column='REV', blank=True, null=True)
    client = models.CharField(db_column='CLIENT', blank=True, max_length=255)
    project = models.CharField(db_column='PROJECT', blank=True, max_length=255)
    number = models.CharField(db_column='NUMBER', blank=True, max_length=255, verbose_name='JOB NUMBER')

    description = models.CharField(db_column='DESCRIPTION', max_length=255,
                                   blank=True, null=True)

    user = models.CharField(db_column='USER', max_length=255, blank=True)
    start = models.CharField(db_column='START', max_length=255, blank=True)

    end_date = models.CharField(db_column='END_DATE', max_length=255,
                                blank=True)

    bt = models.CharField(db_column='BT', max_length=255, blank=True)
    comment = models.CharField(db_column='COMMENT', max_length=255,
                               blank=True, null=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    flowr_job_id = models.IntegerField(blank=True, null=True,
                                       verbose_name='Flowr Job ID',
                                       help_text='ID du job dans flowr')

    def __str__(self):
        return self.user + ': ' + str(self.start) + ' - ' + str(self.end_date)

    class Meta:
        managed = False
        db_table = 'JobLogs'
        verbose_name_plural = 'JobLogs'
        ordering = ['user', 'start']

    @staticmethod
    def get_logs(username, start, end):
        data = Joblogs.objects.filter(user=username, start__range=(start, end))
        return data


class Depts(models.Model):
    id = models.AutoField(primary_key=True)
    deptid = models.IntegerField(blank=True, unique=True)
    name = models.CharField(db_column='NAME', blank=True, max_length=255)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    class Meta:
        managed = False
        db_table = 'Depts'
        verbose_name_plural = 'Depts'


class Jobs(models.Model):
    id = models.IntegerField(primary_key=True)
    idx = models.CharField(max_length=200, blank=True)
    deptid = models.TextField(blank=True, default=0)
    client = models.TextField(db_column='CLIENT', blank=True)
    project = models.TextField(db_column='PROJECT', blank=True)
    number = models.CharField(db_column='NUMBER', max_length=255, blank=True)
    title = models.TextField(db_column='TITLE', blank=True)
    sent = models.CharField(db_column='SENT', max_length=1, default=0)
    active = models.BooleanField(default=True)
    code_affaire = models.CharField(max_length=255, null=True, default=None, 
                                    blank=True)
    est_time = models.CharField(max_length=255, null=True, default=None, 
                                blank=True)
    quote_issuer = models.CharField(blank=True, null=True, default=None, 
                                    max_length=255)
    # Champs pour le mapping avec flowr
    flowr_job_id = models.IntegerField(blank=True, null=True, 
                                       verbose_name='Flowr Job ID',
                                       help_text='ID du job dans flowr')

    def __str__(self):
        return self.number

    class Meta:
        managed = False
        db_table = 'Jobs'
        verbose_name_plural = 'Jobs'

    
    @staticmethod
    def get_quote_issuers():
        return Jobs.objects.values('quote_issuer').filter(~Q(quote_issuer=None)).distinct().all()
    
    def get_flowr_job_data(self):
        """Get flowr job data using flowr_job_id (cross-database access)
        Uses PyMySQL directly for MariaDB 10.0+ compatibility
        """
        if not self.flowr_job_id:
            return None
        
        flowr_conn = None
        try:
            flowr_conn = pymysql.connect(
                host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
                port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
                user=os.environ.get('FLOWR_DB_USER', ''),
                password=os.environ.get('FLOWR_DB_PASSWORD', ''),
                database=os.environ.get('FLOWR_DB_NAME', ''),
                charset='utf8mb4',
            )
            cursor = flowr_conn.cursor()
            cursor.execute("""
                SELECT id, creator, status, state, name, job_number, created, modified
                FROM job 
                WHERE id = %s
            """, [self.flowr_job_id])
            row = cursor.fetchone()
            cursor.close()
            flowr_conn.close()
            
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
            print(f"Error fetching flowr job data: {e}")
            if flowr_conn:
                flowr_conn.close()
        return None
    
    @property
    def is_flowr_active(self):
        """Check if related flowr job is active (cross-database access)"""
        flowr_data = self.get_flowr_job_data()
        return flowr_data and flowr_data.get('state') == 1
    
    def get_flowr_creator_info(self):
        """Get creator information from flowr_db users table
        Uses PyMySQL directly for MariaDB 10.0+ compatibility
        """
        flowr_data = self.get_flowr_job_data()
        if not flowr_data or not flowr_data.get('creator'):
            return None
        
        flowr_conn = None
        try:
            flowr_conn = pymysql.connect(
                host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
                port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
                user=os.environ.get('FLOWR_DB_USER', ''),
                password=os.environ.get('FLOWR_DB_PASSWORD', ''),
                database=os.environ.get('FLOWR_DB_NAME', ''),
                charset='utf8mb4',
            )
            cursor = flowr_conn.cursor()
            cursor.execute("""
                SELECT id, username, client_id 
                FROM users 
                WHERE id = %s
            """, [flowr_data['creator']])
            row = cursor.fetchone()
            cursor.close()
            flowr_conn.close()
            
            if row:
                return {
                    'id': row[0],
                    'username': row[1],
                    'client_id': row[2]
                }
        except Exception as e:
            print(f"Error fetching creator info: {e}")
            if flowr_conn:
                flowr_conn.close()
        return None


class Deptusers(models.Model):
    id = models.AutoField(primary_key=True)
    deptid = models.ForeignKey(Depts, to_field='deptid', verbose_name='Dept ',
                               db_column='deptid', on_delete=models.PROTECT,
                               limit_choices_to={'is_active': True},)
    user = models.ForeignKey(User, to_field='username',
                             db_column='USER', verbose_name='User ', 
                             limit_choices_to={'is_active': True},
                             on_delete=models.PROTECT)

    class Meta:
        managed = False
        db_table = 'DeptUsers'
        ordering = ['user']
        verbose_name_plural = 'DeptUsers'

    def __str__(self):
        return self.user.username + ' - ' + self.deptid.name


class Sites(models.Model):
    id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name
    
    class Meta:
        managed = False
        db_table = 'sites'


class Clients(models.Model):
    idx = models.CharField(max_length=255, blank=True, null=True)
    client = models.TextField(db_column='CLIENT', blank=True, null=True)
    sent = models.CharField(db_column='SENT', max_length=1, default=0)
    #site = models.ForeignKey(Sites, null=True, on_delete=models.PROTECT)
    active = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = 'Clients'
        verbose_name_plural = 'Clients'

    def __str__(self):
        return self.client


class AuthUsers(models.Model):
    id = models.IntegerField(primary_key=True)
    user = models.CharField(db_column='USER', max_length=255)
    password = models.CharField(db_column='PASSWORD', max_length=255)
    super_access = models.CharField(max_length=1)

    class Meta:
        managed = False
        db_table = 'auth_users'
        ordering = ['user']

    def __str__(self):
        return self.user



class Projects(models.Model):
    id = models.IntegerField(primary_key=True)
    idx = models.CharField(max_length=200, blank=True, null=True)
    deptid = models.TextField(blank=True, null=True, default=0)
    client = models.TextField(db_column='CLIENT', blank=True, null=True)
    project = models.TextField(db_column='PROJECT', blank=True, null=True)
    descrip = models.TextField(db_column='DESCRIP', blank=True, null=True)
    active = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = 'PROJECTS'
        verbose_name_plural = 'Projects'

    def __str__(self):
        return self.project


class Costcats(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(db_column='NAME', blank=True, null=True,
                            max_length=255)
    client = models.ForeignKey(Clients, to_field='id', blank=True, null=True,
                               db_column='client_id', default='null', on_delete=models.PROTECT,
                               limit_choices_to={'active': True},)
    deptid = models.ForeignKey(Depts, to_field='deptid', blank=True,
                               null=True, db_column='deptid', limit_choices_to={'is_active': True},
                               verbose_name='Dept ', on_delete=models.PROTECT)
    code = models.CharField(db_column='Code', blank=True, null=True,
                            max_length=5)
    name_jc = models.CharField(db_column='NAME_JC', blank=True, null=True,
                               max_length=255, verbose_name='name')
    active = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = 'CostCats'
        verbose_name_plural = 'CostCats'

    def __str__(self):
        return self.code + ':' + self.name_jc

    def clean(self):
        name = self.code + ':' + self.name_jc
        self.name = name
        self.save()


class LoginInfo(models.Model):
    """
    This model will be used to prevent brute force attacks.
    """
    user = models.CharField(max_length=255)
    try_count = models.IntegerField(default=1)
    last_try = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False


class Hourly(models.Model):
    deptuser = models.ForeignKey(Deptusers, on_delete=models.CASCADE)
    hours = models.FloatField(blank=True)

    class Meta:
        managed = False
        verbose_name_plural = 'Hourly'
        ordering = ['deptuser']

    def __str__(self):
        return str(self.deptuser.user) + ' ' + str(self.hours)


class Company(models.Model):
    name = models.CharField(max_length=255)

    class Meta:
        verbose_name_plural = 'Companies'

    def __str__(self):
        return self.name

    @staticmethod
    def get_dropdown_data():
        data = Company.objects.all()

        return [(i.name, i.name) for i in data]


class UserCompany(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    user = models.ForeignKey(User, on_delete=models.PROTECT, limit_choices_to={'is_active': True},)

    class Meta:
        verbose_name_plural = 'Company assigned to user'
        ordering = ['user']

    def __str__(self):
        return str(self.user.username) + ' : ' + str(self.company.name)

    @staticmethod
    def get_company(username):
        user = User.objects.filter(username=username).first()

        if user is not None:
            user_company = UserCompany.objects.filter(user_id=user.id).first()

            if user_company is not None:
                return user_company.company.name

        return 'PAS DE SOCIÉTÉ ASSIGNÉE'

if __name__ == '__main__':
    print('main')
