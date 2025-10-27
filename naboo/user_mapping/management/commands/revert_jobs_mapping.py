"""
Commande de management pour réinitialiser les flowr_user_id dans la table Jobs.
Met tous les flowr_user_id et flowr_job_id à NULL.
"""
from django.core.management.base import BaseCommand
from django.db import connection, transaction


class Command(BaseCommand):
    help = 'Réinitialise les flowr_user_id et flowr_job_id dans la table Jobs (met à NULL)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Afficher les updates sans les exécuter'
        )
        parser.add_argument(
            '--no-confirm',
            action='store_true',
            help='Ne pas demander de confirmation'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        no_confirm = options['no_confirm']

        cursor = connection.cursor()

        # Vérifier que les colonnes existent
        cursor.execute("SHOW COLUMNS FROM Jobs LIKE 'flowr_job_id'")
        flowr_job_id_exists = cursor.fetchone()

        cursor.execute("SHOW COLUMNS FROM Jobs LIKE 'flowr_user_id'")
        flowr_user_id_exists = cursor.fetchone()

        if not flowr_job_id_exists and not flowr_user_id_exists:
            self.stdout.write(
                self.style.WARNING(
                    'Les colonnes flowr_job_id et flowr_user_id n\'existent pas dans la table Jobs.'
                )
            )
            return

        # Compter les jobs avec flowr_user_id non NULL
        cursor.execute('SELECT COUNT(*) FROM Jobs WHERE flowr_user_id IS NOT NULL')
        count_user_id = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM Jobs WHERE flowr_job_id IS NOT NULL')
        count_job_id = cursor.fetchone()[0]

        if count_user_id == 0 and count_job_id == 0:
            self.stdout.write(
                self.style.WARNING(
                    'Aucun job avec flowr_user_id ou flowr_job_id à réinitialiser.'
                )
            )
            return

        self.stdout.write(f'Jobs avec flowr_user_id à réinitialiser: {count_user_id}')
        self.stdout.write(f'Jobs avec flowr_job_id à réinitialiser: {count_job_id}')

        # Afficher quelques exemples
        cursor.execute(
            'SELECT id, number, flowr_job_id, flowr_user_id FROM Jobs '
            'WHERE flowr_user_id IS NOT NULL OR flowr_job_id IS NOT NULL '
            'LIMIT 5'
        )
        samples = cursor.fetchall()

        self.stdout.write('\nExemples de jobs qui seront réinitialisés:')
        for job_id, number, flowr_job_id, flowr_user_id in samples:
            self.stdout.write(
                f'  - Job {job_id} ({number}): flowr_job_id={flowr_job_id}, '
                f'flowr_user_id={flowr_user_id}'
            )

        # Demander confirmation si pas en mode --no-confirm
        if not no_confirm and not dry_run:
            self.stdout.write(
                '\n' + self.style.WARNING(
                    '⚠ ATTENTION: Cette opération va réinitialiser tous les flowr_user_id '
                    'et flowr_job_id à NULL.'
                )
            )
            confirm = input('Êtes-vous sûr de vouloir continuer? (oui/non): ')
            if confirm.lower() not in ['oui', 'yes', 'y', 'o']:
                self.stdout.write(self.style.ERROR('Opération annulée.'))
                return

        # Réinitialiser les colonnes
        if not dry_run:
            with transaction.atomic():
                if flowr_user_id_exists:
                    cursor.execute('UPDATE Jobs SET flowr_user_id = NULL WHERE flowr_user_id IS NOT NULL')
                    user_id_count = cursor.rowcount

                if flowr_job_id_exists:
                    cursor.execute('UPDATE Jobs SET flowr_job_id = NULL WHERE flowr_job_id IS NOT NULL')
                    job_id_count = cursor.rowcount

                connection.commit()

                self.stdout.write(
                    self.style.SUCCESS(
                        f'\n✓ Jobs réinitialisés avec succès!'
                    )
                )
                if flowr_user_id_exists:
                    self.stdout.write(f'  - flowr_user_id: {user_id_count} jobs réinitialisés')
                if flowr_job_id_exists:
                    self.stdout.write(f'  - flowr_job_id: {job_id_count} jobs réinitialisés')
        else:
            self.stdout.write(
                self.style.WARNING(
                    f'\nMode DRY-RUN: {count_user_id + count_job_id} jobs auraient été réinitialisés.'
                )
            )



