import os
import pymysql
from django.core.management.base import BaseCommand
from django.db import connections


class Command(BaseCommand):
    help = "Syncs flowr_job_id from flowr_db.job into default.JobLogs for 2025/2026 entries"

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        # Step 1: Get all distinct NUMBERs from JobLogs for 2025/2026 where flowr_job_id is NULL
        default_cursor = connections['default'].cursor()
        default_cursor.execute("""
            SELECT DISTINCT NUMBER
            FROM JobLogs
            WHERE flowr_job_id IS NULL
              AND (START LIKE '2025%%' OR START LIKE '2026%%')
              AND NUMBER NOT LIKE '%%NF%%'
              AND NUMBER IS NOT NULL
              AND NUMBER != ''
            ORDER BY START ASC
        """)
        job_numbers = [row[0] for row in default_cursor.fetchall()]

        if not job_numbers:
            self.stdout.write(self.style.WARNING("No JobLogs rows found for 2025/2026 with NULL flowr_job_id."))
            return

        self.stdout.write(f"Found {len(job_numbers)} distinct job numbers to look up in flowr_db.")

        # Step 2: Look up flowr job IDs from flowr_db.job
        flowr_conn = pymysql.connect(
            host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
            port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
            user=os.environ.get('FLOWR_DB_USER', ''),
            password=os.environ.get('FLOWR_DB_PASSWORD', ''),
            database=os.environ.get('FLOWR_DB_NAME', ''),
            charset='utf8mb4',
        )
        flowr_cursor = flowr_conn.cursor()

        # Build mapping: job_number -> flowr job id
        placeholders = ', '.join(['%s'] * len(job_numbers))
        flowr_cursor.execute(
            f"SELECT job_number, id FROM job WHERE job_number IN ({placeholders})",
            job_numbers,
        )
        flowr_map = {row[0]: row[1] for row in flowr_cursor.fetchall()}
        flowr_cursor.close()
        flowr_conn.close()

        matched = len(flowr_map)
        unmatched = len(job_numbers) - matched
        self.stdout.write(f"Matched {matched} job numbers in flowr_db, {unmatched} not found.")

        if not flowr_map:
            self.stdout.write(self.style.WARNING("No matches found. Nothing to update."))
            return

        # Step 3: Update JobLogs.flowr_job_id
        updated_total = 0
        for job_number, flowr_id in flowr_map.items():
            if dry_run:
                default_cursor.execute("""
                    SELECT COUNT(*) FROM JobLogs
                    WHERE NUMBER = %s
                      AND (START LIKE '2025%%' OR START LIKE '2026%%')
                      AND NUMBER NOT LIKE '%%NF%%'
                      AND flowr_job_id IS NULL
                """, [job_number])
                count = default_cursor.fetchone()[0]
                self.stdout.write(f"  [DRY RUN] Would set flowr_job_id={flowr_id} for NUMBER={job_number} ({count} rows)")
                updated_total += count
            else:
                default_cursor.execute("""
                    UPDATE JobLogs
                    SET flowr_job_id = %s
                    WHERE NUMBER = %s
                      AND (START LIKE '2025%%' OR START LIKE '2026%%')
                      AND NUMBER NOT LIKE '%%NF%%'
                      AND flowr_job_id IS NULL
                """, [flowr_id, job_number])
                updated_total += default_cursor.rowcount

        if dry_run:
            self.stdout.write(self.style.SUCCESS(f"[DRY RUN] Would update {updated_total} JobLogs rows total."))
        else:
            self.stdout.write(self.style.SUCCESS(f"Updated {updated_total} JobLogs rows with flowr_job_id."))

        # Log unmatched numbers
        if unmatched:
            unmatched_numbers = [n for n in job_numbers if n not in flowr_map]
            self.stdout.write(self.style.WARNING(f"Unmatched numbers: {', '.join(unmatched_numbers[:20])}"))
            if len(unmatched_numbers) > 20:
                self.stdout.write(f"  ... and {len(unmatched_numbers) - 20} more")
