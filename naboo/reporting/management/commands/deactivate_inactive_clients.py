"""
Django management command to deactivate inactive clients in flowr_db

Based on: DESACTIVATION_CLIENTS_INACTIFS.md
Criteria: Clients active with no job created since 2022-12-31
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from datetime import datetime
import sys
import os
import pymysql


class Command(BaseCommand):
    help = 'Deactivate clients in flowr_db with no job created since 2022-12-31'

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
            help='Show what would be deactivated without actually doing it',
        )
        parser.add_argument(
            '--cutoff-date',
            type=str,
            default='2022-12-31',
            help='Cutoff date (format: YYYY-MM-DD). Clients with no jobs after this date will be deactivated',
        )
        parser.add_argument(
            '--backup',
            action='store_true',
            help='Create backup table before deactivation',
        )
        parser.add_argument(
            '--execute',
            action='store_true',
            help='Actually execute the deactivation (required for safety)',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        cutoff_date = options['cutoff_date']
        create_backup = options['backup']
        execute = options['execute']

        # Validate date format
        try:
            datetime.strptime(cutoff_date, '%Y-%m-%d')
        except ValueError:
            raise CommandError(f'Invalid date format: {cutoff_date}. Use YYYY-MM-DD')

        # Safety check
        if not dry_run and not execute:
            self.stdout.write(self.style.ERROR(
                '⚠️  You must use --execute to actually deactivate clients'
            ))
            self.stdout.write('Use --dry-run to preview changes first')
            sys.exit(1)

        self.stdout.write(self.style.WARNING('=' * 70))
        self.stdout.write(self.style.WARNING('CLIENT DEACTIVATION PROCEDURE'))
        self.stdout.write(self.style.WARNING('=' * 70))
        self.stdout.write(f'Cutoff date: {cutoff_date}')
        self.stdout.write(f'Mode: {"DRY RUN" if dry_run else "EXECUTION"}')
        self.stdout.write('')

        # Step 1: Count clients to deactivate
        self.stdout.write(self.style.HTTP_INFO('STEP 1: Identifying clients to deactivate...'))
        
        flowr_conn = self.get_flowr_connection()
        cursor = flowr_conn.cursor()
        cursor.execute("""
            SELECT 
                c.id,
                c.name,
                c.shortname,
                COUNT(j.id) as total_jobs,
                MAX(j.created) as last_job_date,
                CASE 
                    WHEN MAX(j.created) IS NULL THEN 'Never created jobs'
                    ELSE CONCAT(DATEDIFF(CURDATE(), MAX(j.created)), ' days inactive')
                END as status
            FROM client c
            LEFT JOIN job j ON c.id = j.client_id
            WHERE c.active = 1
            GROUP BY c.id, c.name, c.shortname
            HAVING MAX(j.created) < %s OR MAX(j.created) IS NULL
            ORDER BY last_job_date DESC, c.name
        """, [cutoff_date])
        
        clients = cursor.fetchall()
        cursor.close()
        flowr_conn.close()
            
        if not clients:
            self.stdout.write(self.style.SUCCESS('✅ No clients to deactivate!'))
            return

        self.stdout.write(self.style.WARNING(f'Found {len(clients)} clients to deactivate:'))
        self.stdout.write('')
        
        # Display list
        self.stdout.write(f'{"ID":<8} {"Name":<40} {"Code":<15} {"Jobs":<8} {"Last Job":<12} {"Status":<20}')
        self.stdout.write('-' * 120)
        
        for client in clients[:20]:  # Show first 20
            client_id, name, shortname, total_jobs, last_job, status = client
            last_job_str = str(last_job)[:10] if last_job else 'Never'
            self.stdout.write(
                f'{client_id:<8} {name[:38]:<40} {(shortname or "")[:13]:<15} '
                f'{total_jobs:<8} {last_job_str:<12} {status[:18]:<20}'
            )
        
        if len(clients) > 20:
            self.stdout.write(f'... and {len(clients) - 20} more clients')
        
        self.stdout.write('')

        # Step 2: Create backup if requested
        if create_backup and not dry_run:
            self.stdout.write(self.style.HTTP_INFO('STEP 2: Creating backup table...'))
            backup_table = f'client_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
            
            flowr_conn = self.get_flowr_connection()
            cursor = flowr_conn.cursor()
            cursor.execute(f"""
                CREATE TABLE {backup_table} AS
                SELECT 
                    c.*,
                    NOW() as backup_date,
                    'Backup before mass deactivation' as backup_reason
                FROM client c
                WHERE c.active = 1
            """)
            
            cursor.execute(f'SELECT COUNT(*) FROM {backup_table}')
            backup_count = cursor.fetchone()[0]
            cursor.close()
            flowr_conn.close()
            
            self.stdout.write(self.style.SUCCESS(f'✅ Backup created: {backup_table} ({backup_count} clients)'))
            self.stdout.write('')

        # Step 3: Deactivate
        if dry_run:
            self.stdout.write(self.style.WARNING('🔍 DRY RUN - No changes will be made'))
            self.stdout.write(f'Would deactivate {len(clients)} clients')
        else:
            self.stdout.write(self.style.WARNING('STEP 3: Deactivating clients...'))
            
            # Get IDs
            client_ids = [c[0] for c in clients]
            
            flowr_conn = self.get_flowr_connection()
            cursor = flowr_conn.cursor()
            
            # Create temp table
            cursor.execute("""
                CREATE TEMPORARY TABLE clients_to_deactivate (
                    id INT PRIMARY KEY
                )
            """)
            
            # Insert IDs
            for client_id in client_ids:
                cursor.execute('INSERT INTO clients_to_deactivate (id) VALUES (%s)', [client_id])
            
            # Execute deactivation
            cursor.execute("""
                UPDATE client c
                SET c.active = 0
                WHERE c.id IN (SELECT id FROM clients_to_deactivate)
            """)
            
            affected = cursor.rowcount
            cursor.close()
            flowr_conn.close()
            
            self.stdout.write(self.style.SUCCESS(f'✅ Deactivated {affected} clients'))
            self.stdout.write('')
            
            # Step 4: Verification
            self.stdout.write(self.style.HTTP_INFO('STEP 4: Verification...'))
            
            flowr_conn = self.get_flowr_connection()
            cursor = flowr_conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) 
                FROM client 
                WHERE active = 0 AND id IN (SELECT id FROM clients_to_deactivate)
            """)
            verified_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM client WHERE active = 1')
            active_remaining = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM client WHERE active = 0')
            total_inactive = cursor.fetchone()[0]
            cursor.close()
            flowr_conn.close()
            
            self.stdout.write(f'Verified deactivated: {verified_count}')
            self.stdout.write(f'Active clients remaining: {active_remaining}')
            self.stdout.write(f'Total inactive clients: {total_inactive}')
            
            if verified_count == affected:
                self.stdout.write(self.style.SUCCESS('✅ Verification passed!'))
            else:
                self.stdout.write(self.style.ERROR('❌ Verification failed!'))
                raise CommandError('Deactivation count mismatch!')

        # Summary
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('PROCEDURE COMPLETE'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        
        if dry_run:
            self.stdout.write('')
            self.stdout.write('To actually execute, run with --execute:')
            self.stdout.write(f'  python manage.py deactivate_inactive_clients --execute --cutoff-date {cutoff_date}')
            self.stdout.write('')
            self.stdout.write('To create a backup before execution, add --backup:')
            self.stdout.write(f'  python manage.py deactivate_inactive_clients --execute --backup')

