"""
Commande de management pour mettre à jour la table Jobs avec les flowr_user_id.
Parse job_1.sql et met à jour les enregistrements Jobs.
"""
import re
import os
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection
from user_mapping.models import UserMapping


class Command(BaseCommand):
    help = 'Met à jour la table Jobs avec les flowr_user_id à partir de job_1.sql'

    def add_arguments(self, parser):
        parser.add_argument(
            '--sql-file',
            type=str,
            default='job_1.sql',
            help='Chemin vers le fichier job_1.sql (défaut: job_1.sql dans le répertoire courant)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Afficher les updates sans les exécuter'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Taille des lots pour le traitement (défaut: 100)'
        )

    def handle(self, *args, **options):
        sql_file = options['sql_file']
        dry_run = options['dry_run']
        batch_size = options['batch_size']

        # Vérifier que le fichier existe
        if not os.path.exists(sql_file):
            raise CommandError(f'Le fichier {sql_file} n\'existe pas')

        self.stdout.write(self.style.SUCCESS(f'Lecture du fichier: {sql_file}'))

        # Parser le fichier SQL
        job_creators = self.parse_jobs_sql(sql_file)
        self.stdout.write(f'Trouvé {len(job_creators)} jobs avec créateurs')

        # Mettre à jour les Jobs
        updated, skipped, errors = self.update_jobs(job_creators, batch_size, dry_run)

        # Afficher les résultats
        self.stdout.write(self.style.SUCCESS(f'\n=== Résultats ==='))
        self.stdout.write(f'Jobs mis à jour: {updated}')
        self.stdout.write(f'Jobs ignorés (non trouvés ou créateur inconnu): {skipped}')
        self.stdout.write(f'Erreurs: {errors}')

        if dry_run:
            self.stdout.write(self.style.WARNING('\nMode DRY-RUN: Aucune modification effectuée'))
        else:
            self.stdout.write(self.style.SUCCESS('\nJobs mis à jour avec succès!'))

    def parse_jobs_sql(self, sql_file):
        """
        Parse le fichier job_1.sql et extrait les paires (job_id, creator_id).
        Pattern regex: r'\((\d+),\s*[^,]*,\s*[^,]*,\s*(\d+),'
        """
        job_creators = []
        # Pattern pour capturer (id, ..., ..., creator, ...)
        pattern = re.compile(r'\((\d+),\s*[^,]*,\s*[^,]*,\s*(\d+),')

        with open(sql_file, 'r', encoding='utf-8') as f:
            content = f.read()
            matches = pattern.findall(content)

            for job_id, creator_id in matches:
                job_creators.append({
                    'job_id': int(job_id),
                    'creator_id': int(creator_id)
                })

        return job_creators

    def update_jobs(self, job_creators, batch_size, dry_run=False):
        """
        Met à jour la table Jobs avec les flowr_user_id.
        Utilise du SQL brut pour plus d'efficacité car Jobs est managed=False.
        """
        updated = 0
        skipped = 0
        errors = 0

        cursor = connection.cursor()

        # Vérifier que les colonnes existent
        cursor.execute("SHOW COLUMNS FROM Jobs LIKE 'flowr_job_id'")
        if not cursor.fetchone():
            raise CommandError(
                'La colonne flowr_job_id n\'existe pas dans la table Jobs. '
                'Veuillez d\'abord exécuter la migration.'
            )

        cursor.execute("SHOW COLUMNS FROM Jobs LIKE 'flowr_user_id'")
        if not cursor.fetchone():
            raise CommandError(
                'La colonne flowr_user_id n\'existe pas dans la table Jobs. '
                'Veuillez d\'abord exécuter la migration.'
            )

        # Traiter par lots
        for i in range(0, len(job_creators), batch_size):
            batch = job_creators[i:i + batch_size]
            
            # Transaction par lot
            if not dry_run:
                with transaction.atomic():
                    for job_data in batch:
                        job_id = job_data['job_id']
                        creator_id = job_data['creator_id']

                        try:
                            # Chercher le mapping utilisateur
                            user_mapping = UserMapping.objects.filter(
                                flowr_user_id=creator_id
                            ).first()

                            if not user_mapping:
                                self.stdout.write(
                                    self.style.WARNING(
                                        f'  ⚠ Mapping utilisateur non trouvé pour flowr_user_id: {creator_id}'
                                    )
                                )
                                skipped += 1
                                continue

                            # Mettre à jour le Job
                            cursor.execute(
                                """
                                UPDATE Jobs 
                                SET flowr_job_id = %s, flowr_user_id = %s 
                                WHERE id = %s
                                """,
                                [job_id, user_mapping.flowr_user_id, job_id]
                            )

                            if cursor.rowcount == 0:
                                self.stdout.write(
                                    self.style.WARNING(
                                        f'  ⚠ Job non trouvé avec id: {job_id}'
                                    )
                                )
                                skipped += 1
                                continue

                            self.stdout.write(
                                self.style.SUCCESS(
                                    f'  ✓ Job {job_id} mis à jour avec flowr_user_id: {user_mapping.flowr_user_id}'
                                )
                            )
                            updated += 1

                        except Exception as e:
                            self.stdout.write(
                                self.style.ERROR(
                                    f'  ✗ Erreur pour job {job_id}: {str(e)}'
                                )
                            )
                            errors += 1
            else:
                # En mode dry-run, pas de transaction
                for job_data in batch:
                    job_id = job_data['job_id']
                    creator_id = job_data['creator_id']

                    try:
                        # Chercher le mapping utilisateur
                        user_mapping = UserMapping.objects.filter(
                            flowr_user_id=creator_id
                        ).first()

                        if not user_mapping:
                            self.stdout.write(
                                self.style.WARNING(
                                    f'  ⚠ Mapping utilisateur non trouvé pour flowr_user_id: {creator_id}'
                                )
                            )
                            skipped += 1
                            continue

                        # Simuler la mise à jour (dry-run)
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'  ✓ Job {job_id} serait mis à jour avec flowr_user_id: {user_mapping.flowr_user_id}'
                            )
                        )
                        updated += 1

                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(
                                f'  ✗ Erreur pour job {job_id}: {str(e)}'
                            )
                        )
                        errors += 1

        return updated, skipped, errors