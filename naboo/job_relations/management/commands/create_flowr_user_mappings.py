"""
Management command to create user mappings between flowr_db.users and Django auth_user
"""
from django.core.management.base import BaseCommand
from django.db import connections
from django.contrib.auth.models import User
import os
import pymysql


class Command(BaseCommand):
    help = 'Create user mappings between flowr_db.users and Django auth_user'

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

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be created without actually creating mappings',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        self.stdout.write(self.style.WARNING('Fetching users from flowr_db...'))
        
        # Get flowr_db users
        flowr_users = {}
        try:
            flowr_conn = self.get_flowr_connection()
            cursor = flowr_conn.cursor()
            cursor.execute("SELECT id, username FROM users")
            for row in cursor.fetchall():
                flowr_users[row[0]] = row[1].lower() if row[1] else None
            cursor.close()
            flowr_conn.close()
            
            self.stdout.write(
                self.style.SUCCESS(f'✓ Found {len(flowr_users)} users in flowr_db')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error fetching flowr_db users: {e}')
            )
            return
        
        self.stdout.write(self.style.WARNING('Fetching users from Django auth_user...'))
        
        # Get Django users
        django_users = {}
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("SELECT id, username FROM auth_user")
                for row in cursor.fetchall():
                    django_users[row[0]] = row[1].lower() if row[1] else None
            
            self.stdout.write(
                self.style.SUCCESS(f'✓ Found {len(django_users)} users in Django')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error fetching Django users: {e}')
            )
            return
        
        self.stdout.write(self.style.WARNING('Matching usernames...'))
        
        # Find matches by username (case-insensitive)
        matches = []
        for flowr_id, flowr_username in flowr_users.items():
            if not flowr_username:
                continue
            for django_id, django_username in django_users.items():
                if not django_username:
                    continue
                if flowr_username == django_username:
                    matches.append({
                        'flowr_id': flowr_id,
                        'flowr_username': flowr_username,
                        'django_id': django_id,
                        'django_username': django_username
                    })
                    break
        
        self.stdout.write(
            self.style.SUCCESS(f'✓ Found {len(matches)} matching usernames ({len(matches)/len(flowr_users)*100:.1f}%)')
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('\n--- DRY RUN MODE - No changes will be made ---')
            )
            self.stdout.write('\nFirst 10 matches:')
            for i, match in enumerate(matches[:10], 1):
                self.stdout.write(
                    f"  {i}. {match['flowr_username']} (Flowr ID: {match['flowr_id']}) → "
                    f"Django ID: {match['django_id']}"
                )
            self.stdout.write(f'\nTotal matches that would be created: {len(matches)}')
            return
        
        # Create the mapping table if it doesn't exist
        self.stdout.write(self.style.WARNING('Creating user_mapping table if needed...'))
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_mapping (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        flowr_user_id INT UNIQUE NOT NULL,
                        flowr_username VARCHAR(150) NOT NULL,
                        django_user_id INT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        FOREIGN KEY (django_user_id) REFERENCES auth_user(id),
                        INDEX idx_flowr_user (flowr_user_id),
                        INDEX idx_django_user (django_user_id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """)
            self.stdout.write(self.style.SUCCESS('✓ Table ready'))
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating table: {e}')
            )
            return
        
        # Insert mappings
        self.stdout.write(self.style.WARNING('Inserting user mappings...'))
        created_count = 0
        updated_count = 0
        error_count = 0
        
        for match in matches:
            try:
                with connections['default'].cursor() as cursor:
                    # Check if mapping already exists
                    cursor.execute("""
                        SELECT id FROM user_mapping WHERE flowr_user_id = %s
                    """, [match['flowr_id']])
                    existing = cursor.fetchone()
                    
                    if existing:
                        # Update existing mapping
                        cursor.execute("""
                            UPDATE user_mapping 
                            SET flowr_username = %s, django_user_id = %s
                            WHERE flowr_user_id = %s
                        """, [match['flowr_username'], match['django_id'], match['flowr_id']])
                        updated_count += 1
                    else:
                        # Insert new mapping
                        cursor.execute("""
                            INSERT INTO user_mapping (flowr_user_id, flowr_username, django_user_id)
                            VALUES (%s, %s, %s)
                        """, [match['flowr_id'], match['flowr_username'], match['django_id']])
                        created_count += 1
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f"  Error processing {match['flowr_username']}: {e}")
                )
        
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('User Mapping Complete!'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(f'  ✓ Created: {created_count} new mappings')
        self.stdout.write(f'  ✓ Updated: {updated_count} existing mappings')
        if error_count > 0:
            self.stdout.write(self.style.WARNING(f'  ⚠ Errors: {error_count}'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        
        # Calculate statistics
        try:
            with connections['default'].cursor() as cursor:
                # Total jobs with flowr_job_id
                cursor.execute("""
                    SELECT COUNT(*) FROM Jobs WHERE flowr_job_id IS NOT NULL
                """)
                total_jobs = cursor.fetchone()[0]
                
                # Jobs with mapped creators
                cursor.execute("""
                    SELECT COUNT(DISTINCT j.id)
                    FROM Jobs j
                    INNER JOIN user_mapping um ON j.flowr_user_id = um.flowr_user_id
                    WHERE j.flowr_job_id IS NOT NULL
                """)
                mapped_jobs = cursor.fetchone()[0]
                
                if total_jobs > 0:
                    self.stdout.write('')
                    self.stdout.write(self.style.SUCCESS('Job Statistics:'))
                    self.stdout.write(f'  Total jobs with flowr mapping: {total_jobs}')
                    self.stdout.write(f'  Jobs with mapped creators: {mapped_jobs} ({mapped_jobs/total_jobs*100:.1f}%)')
                    self.stdout.write(f'  Jobs with unmapped creators: {total_jobs - mapped_jobs}')
        except Exception as e:
            self.stdout.write(
                self.style.WARNING(f'Could not calculate job statistics: {e}')
            )

