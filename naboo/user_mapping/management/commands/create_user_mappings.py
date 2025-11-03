"""
Commande de management pour créer les mappings entre utilisateurs Django et flowr.
Récupère les utilisateurs directement depuis la base de données flowr_db.
"""
import os
import pymysql
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.db import transaction
from user_mapping.models import UserMapping


class Command(BaseCommand):
    help = 'Crée les mappings entre utilisateurs Django et flowr depuis la base flowr_db'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Afficher les mappings sans les créer'
        )
        parser.add_argument(
            '--active-only',
            action='store_true',
            help='Mapper uniquement les utilisateurs actifs (is_active=1)'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        active_only = options['active_only']

        # Récupérer les utilisateurs depuis flowr_db
        self.stdout.write(self.style.SUCCESS('Connexion à flowr_db...'))
        flowr_users = self.fetch_flowr_users(active_only)
        self.stdout.write(f'Trouvé {len(flowr_users)} utilisateurs flowr')

        if active_only:
            self.stdout.write(self.style.WARNING('Mode: Utilisateurs actifs uniquement'))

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

    def fetch_flowr_users(self, active_only=False):
        """
        Récupère les utilisateurs directement depuis flowr_db.
        Utilise PyMySQL directement pour supporter les anciennes versions de MariaDB.
        Retourne une liste de dicts: {'id': int, 'username': str}
        """
        flowr_users = []
        
        # Récupérer les credentials depuis les variables d'environnement
        try:
            db_config = {
                'host': os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST')),
                'port': int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
                'user': os.environ['FLOWR_DB_USER'],
                'password': os.environ['FLOWR_DB_PASSWORD'],
                'database': os.environ['FLOWR_DB_NAME'],
                'charset': 'utf8mb4',
            }
        except KeyError as e:
            raise CommandError(f'Variable d\'environnement manquante: {e}')
        
        # Connexion directe avec PyMySQL (supporte MariaDB 10.0+)
        try:
            connection = pymysql.connect(**db_config)
            cursor = connection.cursor()
            
            # Construire la requête
            query = "SELECT id, username FROM users"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY username"
            
            cursor.execute(query)
            rows = cursor.fetchall()
            
            for user_id, username in rows:
                flowr_users.append({
                    'id': user_id,
                    'username': username
                })
            
            cursor.close()
            connection.close()
            
        except pymysql.Error as e:
            raise CommandError(f'Erreur de connexion à flowr_db: {e}')
        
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



