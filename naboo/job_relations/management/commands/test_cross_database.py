"""
Management command to test cross-database functionality
"""
from django.core.management.base import BaseCommand
from django.db import connections
from job_relations.models import JobRelation, FlowrJob
import os
import pymysql


class Command(BaseCommand):
    help = 'Test cross-database connectivity and functionality'

    def get_flowr_connection(self):
        """Get direct PyMySQL connection for MariaDB 10.0+ compatibility"""
        return pymysql.connect(
            host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
            port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
            user=os.environ.get('FLOWR_DB_USER', ''),
            password=os.environ.get('FLOWR_DB_PASSWORD', ''),
            database=os.environ.get('FLOWR_DB_NAME', ''),
            charset='utf8mb4',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('Cross-Database Connection Test'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write('')
        
        # Test 1: Database connections
        self.stdout.write(self.style.WARNING('Test 1: Database Connections'))
        self.stdout.write('-' * 70)
        
        # Test naboo_staging connection
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("SELECT DATABASE(), VERSION()")
                db_info = cursor.fetchone()
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ naboo_staging: {db_info[0]} (MariaDB {db_info[1]})')
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ naboo_staging connection failed: {e}')
            )
            return
        
        # Test flowr_db connection
        try:
            flowr_conn = self.get_flowr_connection()
            cursor = flowr_conn.cursor()
            cursor.execute("SELECT DATABASE(), VERSION()")
            db_info = cursor.fetchone()
            cursor.close()
            flowr_conn.close()
            self.stdout.write(
                self.style.SUCCESS(f'  ✓ flowr_db: {db_info[0]} (MariaDB {db_info[1]})')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ flowr_db connection failed: {e}')
            )
            return
        
        self.stdout.write('')
        
        # Test 2: Table existence
        self.stdout.write(self.style.WARNING('Test 2: Table Existence'))
        self.stdout.write('-' * 70)
        
        # Check Jobs table
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("SHOW TABLES LIKE 'Jobs'")
                if cursor.fetchone():
                    cursor.execute("SELECT COUNT(*) FROM Jobs")
                    count = cursor.fetchone()[0]
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✓ naboo_staging.Jobs: {count:,} records')
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR('  ✗ Jobs table not found')
                    )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Error checking Jobs table: {e}')
            )
        
        # Check job table in flowr_db
        try:
            flowr_conn = self.get_flowr_connection()
            cursor = flowr_conn.cursor()
            cursor.execute("SHOW TABLES LIKE 'job'")
            if cursor.fetchone():
                cursor.execute("SELECT COUNT(*) FROM job")
                count = cursor.fetchone()[0]
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ flowr_db.job: {count:,} records')
                )
            else:
                self.stdout.write(
                    self.style.ERROR('  ✗ job table not found in flowr_db')
                )
            cursor.close()
            flowr_conn.close()
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Error checking job table: {e}')
            )
        
        # Check users table in flowr_db
        try:
            flowr_conn = self.get_flowr_connection()
            cursor = flowr_conn.cursor()
            cursor.execute("SHOW TABLES LIKE 'users'")
            if cursor.fetchone():
                cursor.execute("SELECT COUNT(*) FROM users")
                count = cursor.fetchone()[0]
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ flowr_db.users: {count:,} records')
                )
            else:
                self.stdout.write(
                    self.style.ERROR('  ✗ users table not found in flowr_db')
                )
            cursor.close()
            flowr_conn.close()
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Error checking users table: {e}')
            )
        
        # Check user_mapping table
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("SHOW TABLES LIKE 'user_mapping'")
                if cursor.fetchone():
                    cursor.execute("SELECT COUNT(*) FROM user_mapping")
                    count = cursor.fetchone()[0]
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✓ naboo_staging.user_mapping: {count:,} records')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('  ⚠ user_mapping table not found (run create_user_mappings)')
                    )
        except Exception as e:
            self.stdout.write(
                self.style.WARNING(f'  ⚠ user_mapping not available: {e}')
            )
        
        self.stdout.write('')
        
        # Test 3: Model access
        self.stdout.write(self.style.WARNING('Test 3: Django Model Access'))
        self.stdout.write('-' * 70)
        
        # JobRelation model
        try:
            total_jobs = JobRelation.objects.count()
            jobs_with_flowr = JobRelation.objects.filter(flowr_job_id__isnull=False).count()
            self.stdout.write(
                self.style.SUCCESS(f'  ✓ JobRelation model: {total_jobs:,} total jobs')
            )
            self.stdout.write(
                self.style.SUCCESS(f'  ✓ Jobs with flowr_job_id: {jobs_with_flowr:,} ({jobs_with_flowr/total_jobs*100:.1f}%)')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Error accessing JobRelation: {e}')
            )
        
        # FlowrJob model
        try:
            flowr_job_count = FlowrJob.objects.using('flowr_db').count()
            self.stdout.write(
                self.style.SUCCESS(f'  ✓ FlowrJob model: {flowr_job_count:,} jobs')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Error accessing FlowrJob: {e}')
            )
        
        self.stdout.write('')
        
        # Test 4: Cross-database queries
        self.stdout.write(self.style.WARNING('Test 4: Cross-Database Queries'))
        self.stdout.write('-' * 70)
        
        try:
            # Get a job with flowr mapping
            job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()
            
            if job:
                self.stdout.write(
                    self.style.SUCCESS(f'  Testing with Job: {job.NUMBER} (ID: {job.id})')
                )
                self.stdout.write(
                    self.style.SUCCESS(f'    - Client: {job.CLIENT}')
                )
                self.stdout.write(
                    self.style.SUCCESS(f'    - Flowr Job ID: {job.flowr_job_id}')
                )
                
                # Test flowr_job property
                flowr_data = job.flowr_job
                if flowr_data:
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✓ Cross-database access to flowr job data')
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f'    - Flowr Name: {flowr_data["name"]}')
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f'    - Flowr Status: {flowr_data["status"]}')
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f'    - Flowr State: {"Active" if flowr_data["state"] else "Inactive"}')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('  ⚠ Could not fetch flowr job data')
                    )
                
                # Test is_flowr_active property
                is_active = job.is_flowr_active
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ is_flowr_active property: {is_active}')
                )
                
                # Test get_flowr_creator_info
                creator = job.get_flowr_creator_info()
                if creator:
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✓ Flowr creator info retrieved')
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f'    - Creator: {creator["username"]} (ID: {creator["id"]})')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('  ⚠ No creator info available')
                    )
                
                # Test get_django_owner_info
                owner = job.get_django_owner_info()
                if owner:
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✓ Django owner mapping retrieved')
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f'    - Owner: {owner["username"]} (Django ID: {owner["id"]})')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('  ⚠ Creator not mapped to Django user')
                    )
            else:
                self.stdout.write(
                    self.style.WARNING('  ⚠ No jobs with flowr_job_id found')
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Error in cross-database queries: {e}')
            )
        
        self.stdout.write('')
        
        # Test 5: Statistics
        self.stdout.write(self.style.WARNING('Test 5: Mapping Statistics'))
        self.stdout.write('-' * 70)
        
        try:
            with connections['default'].cursor() as cursor:
                # Total jobs
                cursor.execute("SELECT COUNT(*) FROM Jobs")
                total = cursor.fetchone()[0]
                
                # Jobs with flowr_job_id
                cursor.execute("SELECT COUNT(*) FROM Jobs WHERE flowr_job_id IS NOT NULL")
                with_flowr = cursor.fetchone()[0]
                
                # Jobs with flowr_user_id
                cursor.execute("SELECT COUNT(*) FROM Jobs WHERE flowr_user_id IS NOT NULL")
                with_creator = cursor.fetchone()[0]
                
                self.stdout.write(
                    self.style.SUCCESS(f'  Total jobs: {total:,}')
                )
                self.stdout.write(
                    self.style.SUCCESS(f'  Jobs with flowr_job_id: {with_flowr:,} ({with_flowr/total*100:.1f}%)')
                )
                self.stdout.write(
                    self.style.SUCCESS(f'  Jobs with flowr_user_id: {with_creator:,} ({with_creator/total*100:.1f}%)')
                )
                
                # Check if user_mapping exists
                cursor.execute("SHOW TABLES LIKE 'user_mapping'")
                if cursor.fetchone():
                    cursor.execute("""
                        SELECT COUNT(DISTINCT j.id)
                        FROM Jobs j
                        INNER JOIN user_mapping um ON j.flowr_user_id = um.flowr_user_id
                        WHERE j.flowr_job_id IS NOT NULL
                    """)
                    mapped = cursor.fetchone()[0]
                    self.stdout.write(
                        self.style.SUCCESS(f'  Jobs with mapped Django owners: {mapped:,} ({mapped/with_flowr*100:.1f}%)')
                    )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Error calculating statistics: {e}')
            )
        
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('Test Complete!'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write('')
        
        # Recommendations
        self.stdout.write(self.style.WARNING('Recommendations:'))
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("SHOW TABLES LIKE 'user_mapping'")
                if not cursor.fetchone():
                    self.stdout.write(
                        self.style.WARNING('  → Run: python manage.py create_user_mappings')
                    )
                    self.stdout.write(
                        self.style.WARNING('     (to create user mappings between flowr and Django)')
                    )
        except:
            pass
        
        self.stdout.write(
            self.style.SUCCESS('  → Access admin interface at: /admin/job_relations/')
        )
        self.stdout.write(
            self.style.SUCCESS('  → Read documentation: job_relations/README.md')
        )
        self.stdout.write('')

