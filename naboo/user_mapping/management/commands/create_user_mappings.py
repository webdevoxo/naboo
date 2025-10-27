"""
Commande de management pour créer les mappings entre utilisateurs Django et flowr.
Parse users.sql et crée les enregistrements UserMapping.
"""
import re
import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.db import transaction
from user_mapping.models import UserMapping


class Command(BaseCommand):
    help = 'Crée les mappings entre utilisateurs Django et flowr à partir de users.sql'

    def add_arguments(self, parser):
        parser.add_argument(
            '--sql-file',
            type=str,
            default='users.sql',
            help='Chemin vers le fichier users.sql (défaut: users.sql dans le répertoire courant)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Afficher les mappings sans les créer'
        )

    def handle(self, *args, **options):
        sql_file = options['sql_file']
        dry_run = options['dry_run']

        # Vérifier que le fichier existe
        if not os.path.exists(sql_file):
            raise CommandError(f'Le fichier {sql_file} n\'existe pas')

        self.stdout.write(self.style.SUCCESS(f'Lecture du fichier: {sql_file}'))

        # Parser le fichier SQL
        flowr_users = self.parse_users_sql(sql_file)
        self.stdout.write(f'Trouvé {len(flowr_users)} utilisateurs flowr')

        # Créer les mappings
        created, skipped, errors = self.create_mappings(flowr_users, dry_run)

        # Afficher les résultats
        self.stdout.write(self.style.SUCCESS(f'\n=== Résultats ==='))
        self.stdout.write(f'Mappings créés: {created}')
        self.stdout.write(f'Utilisateurs ignorés (déjà mappés ou non trouvés): {skipped}')
        self.stdout.write(f'Erreurs: {errors}')

        if dry_run:
            self.stdout.write(self.style.WARNING('\nMode DRY-RUN: Aucune modification effectuée'))
        else:
            self.stdout.write(self.style.SUCCESS('\nMappings créés avec succès!'))

    def parse_users_sql(self, sql_file):
        """
        Parse le fichier users.sql et extrait les paires (id, username).
        Pattern regex: r'\((\d+),\s*\'([^\']+)\','
        """
        flowr_users = []
        pattern = re.compile(r'\((\d+),\s*\'([^\']+)\',')

        with open(sql_file, 'r', encoding='utf-8') as f:
            content = f.read()
            matches = pattern.findall(content)

            for user_id, username in matches:
                flowr_users.append({
                    'id': int(user_id),
                    'username': username
                })

        return flowr_users

    @transaction.atomic
    def create_mappings(self, flowr_users, dry_run=False):
        """
        Crée les mappings entre utilisateurs Django et flowr.
        Utilise un matching case-insensitive sur les usernames.
        """
        created = 0
        skipped = 0
        errors = 0

        for flowr_user in flowr_users:
            flowr_id = flowr_user['id']
            flowr_username = flowr_user['username']

            try:
                # Chercher l'utilisateur Django (case-insensitive)
                django_user = User.objects.filter(
                    username__iexact=flowr_username
                ).first()

                if not django_user:
                    self.stdout.write(
                        self.style.WARNING(
                            f'  ⚠ Utilisateur Django non trouvé pour: {flowr_username}'
                        )
                    )
                    skipped += 1
                    continue

                # Vérifier si un mapping existe déjà
                existing_mapping = UserMapping.objects.filter(user=django_user).first()
                if existing_mapping:
                    self.stdout.write(
                        self.style.WARNING(
                            f'  ⚠ Mapping déjà existant pour: {django_user.username}'
                        )
                    )
                    skipped += 1
                    continue

                # Créer le mapping
                if not dry_run:
                    UserMapping.objects.create(
                        user=django_user,
                        flowr_user_id=flowr_id,
                        flowr_username=flowr_username
                    )

                self.stdout.write(
                    self.style.SUCCESS(
                        f'  ✓ Mapping créé: {django_user.username} → flowr:{flowr_id}'
                    )
                )
                created += 1

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'  ✗ Erreur pour {flowr_username}: {str(e)}'
                    )
                )
                errors += 1

        return created, skipped, errors



