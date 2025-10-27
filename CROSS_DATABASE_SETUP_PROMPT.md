# Cross-Database Django Setup Prompt

## Project Overview
You are working with a Django project called "Naboo" that needs to establish cross-database relationships between two MySQL/MariaDB databases:
- **Local Database**: `naboo_staging` (port 5506)
- **Remote Database**: `flowr_db` (port 5507)

## Database Structure

### Local Database (`naboo_staging`)
- **Jobs Table**: Contains job data with `flowr_job_id` field for cross-database mapping
- **Other Tables**: Various Django app tables (reporting, logsaver, etc.)

### Remote Database (`flowr_db`)
- **job Table**: Contains flowr job data with `id` as primary key
- **users Table**: Contains user information with `id` as primary key

## Required Cross-Database Relationship
**Primary Goal**: Map `naboo_staging.Jobs.flowr_job_id` to `flowr_db.job.id`

## Implementation Steps

### 1. Database Configuration
```python
# settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'naboo_staging',
        'HOST': 'localhost',
        'PORT': '5506',
        'USER': 'naboo_staging',
        'PASSWORD': 'naboo_staging',
    },
    'flowr_db': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'flowr_db',
        'HOST': 'localhost',
        'PORT': '5507',
        'USER': 'flowr_db',
        'PASSWORD': 'flowr_db',
    }
}
```

### 2. Create Cross-Database App
```bash
python manage.py startapp job_relations
```

### 3. Model Implementation

#### FlowrJob Model (for flowr_db.job)
```python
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
    # ... other fields as needed
    
    objects = FlowrJobManager()
    
    class Meta:
        managed = False
        db_table = 'job'
        app_label = 'job_relations'
```

#### JobRelation Model (for local Jobs table)
```python
class JobRelationManager(models.Manager):
    """Custom manager for cross-database job operations"""
    
    def get_flowr_job(self, flowr_job_id):
        """Get flowr job data by ID"""
        try:
            with connections['flowr_db'].cursor() as cursor:
                cursor.execute("""
                    SELECT id, creator, status, state, name, job_number, created, modified
                    FROM job 
                    WHERE id = %s
                """, [flowr_job_id])
                row = cursor.fetchone()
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
        return None

class JobRelation(models.Model):
    """Model representing local Jobs table with cross-database relationship"""
    
    id = models.AutoField(primary_key=True)
    CLIENT = models.TextField(null=True, blank=True)
    PROJECT = models.TextField(null=True, blank=True)
    NUMBER = models.CharField(max_length=255, null=True, blank=True)
    TITLE = models.TextField(null=True, blank=True)
    active = models.BooleanField(null=True, blank=True)
    flowr_job_id = models.IntegerField(null=True, blank=True, help_text="ID from flowr_db.job table")
    # ... other fields as needed
    
    objects = JobRelationManager()
    
    class Meta:
        db_table = 'Jobs'
        verbose_name = 'Job Relation'
        verbose_name_plural = 'Job Relations'
    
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
        """Get creator information from flowr_db users table"""
        flowr_data = self.flowr_job
        if not flowr_data or not flowr_data.get('creator'):
            return None
        try:
            with connections['flowr_db'].cursor() as cursor:
                cursor.execute("""
                    SELECT id, username, client_id 
                    FROM users 
                    WHERE id = %s
                """, [flowr_data['creator']])
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'username': row[1],
                        'client_id': row[2]
                    }
        except Exception as e:
            print(f"Error fetching creator info: {e}")
        return None
```

### 4. Admin Interface
```python
@admin.register(JobRelation)
class JobRelationAdmin(admin.ModelAdmin):
    """Admin interface for job relations with cross-database access"""
    
    list_display = ('id', 'CLIENT', 'PROJECT', 'NUMBER', 'flowr_job_id', 'active', 'flowr_status', 'owner')
    list_filter = ('active', 'billable', 'job_updated_at')
    search_fields = ('id', 'CLIENT', 'PROJECT', 'NUMBER', 'flowr_job_id')
    readonly_fields = ('job_updated_at',)
    
    fieldsets = (
        ('Job Information', {
            'fields': ('CLIENT', 'PROJECT', 'NUMBER', 'TITLE')
        }),
        ('Flowr Database Mapping', {
            'fields': ('flowr_job_id', 'active')
        }),
        ('Job Details', {
            'fields': ('idx', 'deptid', 'SENT', 'code_affaire', 'est_time', 'quote_issuer', 'billable'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('job_updated_at',),
            'classes': ('collapse',)
        }),
    )
    
    def flowr_status(self, obj):
        """Display flowr job status"""
        if obj.flowr_job_id:
            flowr_data = obj.flowr_job
            if flowr_data:
                status = "Active" if flowr_data.get('state') == 1 else "Inactive"
                return f"{status} - {flowr_data.get('status', 'N/A')}"
            return "Not Found"
        return "No Mapping"
    flowr_status.short_description = 'Flowr Status'
    
    def owner(self, obj):
        """Display Django owner info"""
        django_owner = obj.get_django_owner_info()
        if django_owner:
            return f"{django_owner['username']} ({django_owner['id']})"
        return "Not Mapped"
    owner.short_description = 'Owner'
```

### 5. Add to INSTALLED_APPS
```python
INSTALLED_APPS = [
    # ... other apps
    'job_relations.apps.JobRelationsConfig',
    # ... other apps
]
```

## User Mapping System

### Overview
Map `flowr_db.users` to Django `auth_user` for creator resolution.

### Create User Mappings
```bash
# Create user mappings between flowr_db.users and Django auth_user
python manage.py create_user_mappings

# Dry run to see what would be created
python manage.py create_user_mappings --dry-run
```

### User Mapping Table
```sql
CREATE TABLE user_mapping (
    id INT AUTO_INCREMENT PRIMARY KEY,
    flowr_user_id INT UNIQUE NOT NULL,
    flowr_username VARCHAR(20) NOT NULL,
    django_user_id INT NOT NULL,
    FOREIGN KEY (django_user_id) REFERENCES auth_user(id)
);
```

### Mapping Statistics
- **Flowr DB users**: 741
- **Django users**: 798
- **Username matches**: 236 (31.8%)
- **Job creator mapping**: 69.2% success rate
- **Jobs with mapped creators**: 41,444
- **Jobs with unmapped creators**: 5,653

## Usage Examples

### Basic Cross-Database Access
```python
from job_relations.models import JobRelation

# Get a job with flowr mapping
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()

# Access flowr job data
flowr_data = job.flowr_job
print(f"Flowr job name: {flowr_data['name']}")
print(f"Flowr job status: {flowr_data['status']}")

# Check if flowr job is active
is_active = job.is_flowr_active

# Get flowr creator information
flowr_creator = job.get_flowr_creator_info()
print(f"Flowr creator: {flowr_creator['username']}")

# Get Django owner information (mapped)
django_owner = job.get_django_owner_info()
if django_owner:
    print(f"Django owner: {django_owner['username']} ({django_owner['id']})")
else:
    print("Owner not mapped to Django user")
```

### Working with Mapped Owners
```python
# Get jobs with mapped owners
jobs_with_mapped_owners = JobRelation.objects.filter(flowr_job_id__isnull=False)

for job in jobs_with_mapped_owners:
    flowr_creator = job.get_flowr_creator_info()
    django_owner = job.get_django_owner_info()
    
    if django_owner:
        print(f"Job {job.id}: Owned by {django_owner['username']} (Django ID: {django_owner['id']})")
    else:
        print(f"Job {job.id}: Created by {flowr_creator['username']} (Flowr ID: {flowr_creator['id']}) - Not mapped")
```

### Extending Existing Models
If you have existing models (like `reporting.models.Jobs`) that already have `flowr_job_id`, you can add cross-database methods:

```python
# In reporting/models.py
from django.db import connections

class Jobs(models.Model):
    # ... existing fields
    flowr_job_id = models.IntegerField(null=True, default=None, blank=True)
    
    def get_flowr_job_data(self):
        """Get flowr job data using flowr_job_id"""
        if not self.flowr_job_id:
            return None
        try:
            with connections['flowr_db'].cursor() as cursor:
                cursor.execute("""
                    SELECT id, creator, status, state, name, job_number, created, modified
                    FROM job 
                    WHERE id = %s
                """, [self.flowr_job_id])
                row = cursor.fetchone()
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
        return None
    
    @property
    def is_flowr_active(self):
        """Check if related flowr job is active"""
        flowr_data = self.get_flowr_job_data()
        return flowr_data and flowr_data.get('state') == 1
```

## Database Setup and Import

### Docker Container Setup
```yaml
# docker-compose.yml
services:
  db:
    image: mariadb:lts-noble
    volumes:
      - db_data:/var/lib/mysql:Z
    environment:
      - MARIADB_USER=naboo_staging
      - MARIADB_PASSWORD=naboo_staging
      - MARIADB_DATABASE=naboo_staging
      - MARIADB_ROOT_PASSWORD=naboo_staging
    ports:
      - "127.0.0.1:5506:3306"

  flowr_db:
    image: mariadb:lts-noble
    volumes:
      - flowr_db_data:/var/lib/mysql:Z
    environment:
      - MARIADB_USER=flowr_db
      - MARIADB_PASSWORD=flowr_db
      - MARIADB_DATABASE=flowr_db
      - MARIADB_ROOT_PASSWORD=flowr_db
    ports:
      - "127.0.0.1:5507:3306"
  
  adminer:
    build:
      context: .
      dockerfile: Dockerfile.adminer
    restart: always
    ports:
      - "127.0.0.1:7122:8080"
    environment:
      - ADMINER_DEFAULT_SERVER=db
  
volumes:
  db_data:
  flowr_db_data:
```

### Manual Import of flowr_prod.sql.gz

#### Method 1: Direct Import via Docker Exec
```bash
# Start the containers
docker-compose up -d

# Import the compressed SQL file directly into flowr_db container
gunzip -c flowr_prod.sql.gz | docker exec -i naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db

# Alternative: If the container name is different, check with:
docker ps

# Then use the correct container name:
gunzip -c flowr_prod.sql.gz | docker exec -i <container_name> mariadb -u flowr_db -pflowr_db flowr_db
```

#### Method 2: Copy File to Container First
```bash
# Copy the SQL file to the container
docker cp flowr_prod.sql.gz naboo-flowr_db-1:/tmp/

# Extract and import inside the container
docker exec -it naboo-flowr_db-1 bash
cd /tmp
gunzip flowr_prod.sql.gz
mariadb -u flowr_db -pflowr_db flowr_db < flowr_prod.sql
exit
```

#### Method 3: Using Volume Mount (for repeated imports)
```yaml
# Add to docker-compose.yml flowr_db service:
volumes:
  - ./flowr_prod.sql.gz:/tmp/flowr_prod.sql.gz:ro
  - flowr_db_data:/var/lib/mysql:Z
```

Then import:
```bash
# Extract and import
docker exec -it naboo-flowr_db-1 bash
cd /tmp
gunzip -c flowr_prod.sql.gz | mariadb -u flowr_db -pflowr_db flowr_db
exit
```

#### Verification Commands
```bash
# Check if import was successful
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SHOW TABLES;"

# Check job table count
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SELECT COUNT(*) FROM job;"

# Check users table count
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SELECT COUNT(*) FROM users;"
```

#### Troubleshooting Import Issues
```bash
# If import fails due to permissions:
docker exec -it naboo-flowr_db-1 mariadb -u root -pflowr_db flowr_db -e "GRANT ALL PRIVILEGES ON flowr_db.* TO 'flowr_db'@'%'; FLUSH PRIVILEGES;"

# If import fails due to large file size:
# Increase MariaDB timeout settings in docker-compose.yml
environment:
  - MARIADB_USER=flowr_db
  - MARIADB_PASSWORD=flowr_db
  - MARIADB_DATABASE=flowr_db
  - MARIADB_ROOT_PASSWORD=flowr_db
command: --innodb-buffer-pool-size=256M --max-allowed-packet=64M --wait-timeout=28800
```

## Key Points to Remember

1. **Database Connections**: Always use `connections['flowr_db']` for cross-database queries
2. **Model Managers**: Use custom managers to route queries to correct databases
3. **Error Handling**: Always wrap cross-database queries in try-catch blocks
4. **Performance**: Cross-database queries are slower, use them judiciously
5. **Admin Interface**: Don't include primary key fields in admin fieldsets
6. **Testing**: Test both databases are accessible before implementing

## Common Issues and Solutions

### Issue: "Table doesn't exist" error
**Solution**: Check database connection configuration and table names

### Issue: "Manager isn't accessible via instances" error
**Solution**: Use `ModelClass.objects.method()` instead of `self.objects.method()`

### Issue: Admin form KeyError for 'id' field
**Solution**: Remove primary key fields from admin fieldsets

### Issue: Cross-database queries timing out
**Solution**: Add proper error handling and consider caching frequently accessed data

## Management Commands

### Create User Mappings
```bash
# Create user mappings between flowr_db.users and Django auth_user
python manage.py create_user_mappings

# Dry run to see what would be created
python manage.py create_user_mappings --dry-run
```

### Management Command Code
```python
# naboo/job_relations/management/commands/create_user_mappings.py
from django.core.management.base import BaseCommand
from django.db import connections
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Create user mappings between flowr_db.users and Django auth_user'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be created without actually creating mappings',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        # Get flowr_db users
        flowr_users = {}
        with connections['flowr_db'].cursor() as cursor:
            cursor.execute("SELECT id, username FROM users")
            for row in cursor.fetchall():
                flowr_users[row[0]] = row[1].lower()
        
        # Get Django users
        django_users = {}
        with connections['default'].cursor() as cursor:
            cursor.execute("SELECT id, username FROM auth_user")
            for row in cursor.fetchall():
                django_users[row[0]] = row[1].lower()
        
        # Find matches by username (case-insensitive)
        matches = []
        for flowr_id, flowr_username in flowr_users.items():
            for django_id, django_username in django_users.items():
                if flowr_username == django_username:
                    matches.append({
                        'flowr_id': flowr_id,
                        'flowr_username': flowr_username,
                        'django_id': django_id,
                        'django_username': django_username
                    })
                    break
        
        if not dry_run:
            # Create the mapping table
            with connections['default'].cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_mapping (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        flowr_user_id INT UNIQUE NOT NULL,
                        flowr_username VARCHAR(20) NOT NULL,
                        django_user_id INT NOT NULL,
                        FOREIGN KEY (django_user_id) REFERENCES auth_user(id)
                    )
                """)
            
            # Insert mappings
            created_count = 0
            for match in matches:
                try:
                    with connections['default'].cursor() as cursor:
                        cursor.execute("""
                            INSERT INTO user_mapping (flowr_user_id, flowr_username, django_user_id)
                            VALUES (%s, %s, %s)
                            ON DUPLICATE KEY UPDATE
                            flowr_username = VALUES(flowr_username),
                            django_user_id = VALUES(django_user_id)
                        """, [match['flowr_id'], match['flowr_username'], match['django_id']])
                        created_count += 1
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f"Error creating mapping for {match['flowr_username']}: {e}")
                    )
            
            self.stdout.write(
                self.style.SUCCESS(f"Successfully created/updated {created_count} user mappings")
            )
```

### Testing Commands
```bash
# Check Django configuration
python manage.py check

# Test cross-database access
python manage.py shell -c "from job_relations.models import JobRelation; job = JobRelation.objects.filter(flowr_job_id__isnull=False).first(); print(job.flowr_job)"

# Test user mapping
python manage.py shell -c "from job_relations.models import JobRelation; job = JobRelation.objects.filter(flowr_job_id__isnull=False).first(); print(f'Flowr creator: {job.get_flowr_creator_info()}'); print(f'Django owner: {job.get_django_owner_info()}')"

# Start development server
python manage.py runserver 0.0.0.0:8000
```

This setup provides a robust cross-database relationship system that allows you to access `flowr_db.job` data from `naboo_staging.Jobs` through the `flowr_job_id` field.
