#!/usr/bin/env python
"""
Script de synchronisation des jobs flowr vers naboo_staging
Usage: python sync_flowr_jobs.py
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'naboo.settings')
django.setup()

from django.db import connections
from reporting.models import Jobs
from user_mapping.models import UserMapping

def sync_flowr_jobs_for_creator(creator_id):
    """
    Synchronise les jobs actifs d'un creator depuis flowr_db vers naboo_staging
    """
    print(f"\n{'='*80}")
    print(f"SYNCHRONISATION DES JOBS POUR CREATOR {creator_id}")
    print(f"{'='*80}")
    
    # 1. Récupérer les jobs actifs du creator dans flowr_db
    flowr_jobs = []
    with connections['flowr_db'].cursor() as cursor:
        cursor.execute("""
            SELECT id, job_number, name, creator, state, created, modified
            FROM job
            WHERE creator = %s AND state = 1
            ORDER BY created DESC
        """, [creator_id])
        
        flowr_jobs = cursor.fetchall()
    
    print(f"\nJobs trouvés dans flowr_db pour creator {creator_id} : {len(flowr_jobs)}")
    
    if not flowr_jobs:
        print("Aucun job actif trouvé dans flowr_db")
        return
    
    # 2. Vérifier quels jobs existent déjà dans naboo_staging
    existing_jobs = {}
    for job in Jobs.objects.filter(flowr_job_id__isnull=False):
        existing_jobs[job.flowr_job_id] = job
    
    print(f"\nJobs déjà synchronisés dans naboo_staging : {len(existing_jobs)}")
    
    # 3. Traiter chaque job flowr
    created_count = 0
    updated_count = 0
    
    for flowr_job in flowr_jobs:
        flowr_id, job_number, name, creator, state, created, modified = flowr_job
        
        if flowr_id in existing_jobs:
            # Job existe déjà - vérifier s'il faut le mettre à jour
            naboo_job = existing_jobs[flowr_id]
            if naboo_job.flowr_user_id != creator:
                naboo_job.flowr_user_id = creator
                naboo_job.save()
                updated_count += 1
                print(f"✓ Mis à jour : {naboo_job.number} (flowr_user_id: {creator})")
        else:
            # Créer un nouveau job dans naboo_staging
            try:
                new_job = Jobs.objects.create(
                    client=f"Client_{creator}",  # Valeur par défaut
                    project=f"Project_{job_number}",
                    number=f"JOB-{job_number}",
                    title=name,
                    flowr_job_id=flowr_id,
                    flowr_user_id=creator,
                    active=1
                )
                created_count += 1
                print(f"✓ Créé : {new_job.number} - {new_job.title}")
            except Exception as e:
                print(f"✗ Erreur création job {flowr_id}: {e}")
    
    print(f"\n{'='*80}")
    print(f"RÉSULTAT SYNCHRONISATION")
    print(f"{'='*80}")
    print(f"Jobs créés : {created_count}")
    print(f"Jobs mis à jour : {updated_count}")
    print(f"Total traité : {created_count + updated_count}")

def check_user_mapping(creator_id):
    """
    Vérifier si le creator a un mapping utilisateur Django
    """
    print(f"\n{'='*80}")
    print(f"VÉRIFICATION USER MAPPING POUR CREATOR {creator_id}")
    print(f"{'='*80}")
    
    try:
        mapping = UserMapping.objects.get(flowr_user_id=creator_id)
        print(f"✓ Mapping trouvé : {mapping.user.username} → flowr:{mapping.flowr_user_id}")
        return mapping.user
    except UserMapping.DoesNotExist:
        print(f"✗ Aucun mapping trouvé pour flowr_user_id = {creator_id}")
        print("\nMappings disponibles :")
        for mapping in UserMapping.objects.all()[:10]:
            print(f"  - {mapping.user.username} → flowr:{mapping.flowr_user_id}")
        return None

if __name__ == "__main__":
    creator_id = 10  # Creator à synchroniser
    
    # Vérifier le mapping utilisateur
    django_user = check_user_mapping(creator_id)
    
    if django_user:
        print(f"\nUtilisateur Django associé : {django_user.username}")
        sync_flowr_jobs_for_creator(creator_id)
    else:
        print(f"\n⚠️  ATTENTION : Pas de mapping pour creator {creator_id}")
        print("Les jobs seront créés mais ne seront pas visibles dans l'interface")
        print("car l'utilisateur Django n'a pas de UserMapping correspondant.")
        
        response = input("\nContinuer quand même ? (y/N): ")
        if response.lower() == 'y':
            sync_flowr_jobs_for_creator(creator_id)
        else:
            print("Synchronisation annulée.")
