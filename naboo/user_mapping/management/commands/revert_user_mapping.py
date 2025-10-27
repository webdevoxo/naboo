"""
Commande de management pour supprimer tous les mappings utilisateurs.
Permet de réverter l'opération de create_user_mappings.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from user_mapping.models import UserMapping


class Command(BaseCommand):
    help = 'Supprime tous les mappings utilisateurs (opération réversible)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Afficher les suppressions sans les exécuter'
        )
        parser.add_argument(
            '--no-confirm',
            action='store_true',
            help='Ne pas demander de confirmation'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        no_confirm = options['no_confirm']

        # Compter les mappings existants
        total_mappings = UserMapping.objects.count()

        if total_mappings == 0:
            self.stdout.write(self.style.WARNING('Aucun mapping utilisateur trouvé.'))
            return

        self.stdout.write(f'Nombre de mappings à supprimer: {total_mappings}')

        # Afficher quelques exemples
        sample_mappings = UserMapping.objects.all()[:5]
        self.stdout.write('\nExemples de mappings qui seront supprimés:')
        for mapping in sample_mappings:
            self.stdout.write(f'  - {mapping}')

        if len(sample_mappings) < total_mappings:
            self.stdout.write(f'  ... et {total_mappings - len(sample_mappings)} autres')

        # Demander confirmation si pas en mode --no-confirm
        if not no_confirm and not dry_run:
            self.stdout.write('\n' + self.style.WARNING('⚠ ATTENTION: Cette opération va supprimer tous les mappings utilisateurs.'))
            confirm = input('Êtes-vous sûr de vouloir continuer? (oui/non): ')
            if confirm.lower() not in ['oui', 'yes', 'y', 'o']:
                self.stdout.write(self.style.ERROR('Opération annulée.'))
                return

        # Supprimer les mappings
        if not dry_run:
            with transaction.atomic():
                deleted_count, _ = UserMapping.objects.all().delete()
                self.stdout.write(
                    self.style.SUCCESS(
                        f'\n✓ {deleted_count} mappings utilisateurs supprimés avec succès!'
                    )
                )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f'\nMode DRY-RUN: {total_mappings} mappings auraient été supprimés.'
                )
            )



