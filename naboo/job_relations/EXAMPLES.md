# Exemples d'utilisation - Cross-Database

Collection d'exemples pratiques pour utiliser le système cross-database.

## 📋 Table des matières

1. [Requêtes de base](#requêtes-de-base)
2. [Accès cross-database](#accès-cross-database)
3. [Mappings utilisateurs](#mappings-utilisateurs)
4. [Interface Admin](#interface-admin)
5. [Vues Django](#vues-django)
6. [Scripts utilitaires](#scripts-utilitaires)

---

## Requêtes de base

### Récupérer tous les jobs avec mapping flowr

```python
from job_relations.models import JobRelation

# Tous les jobs mappés
jobs = JobRelation.objects.filter(flowr_job_id__isnull=False)
print(f"Total jobs mappés: {jobs.count()}")

# Premier job mappé
job = jobs.first()
print(f"Job: {job.NUMBER} - {job.CLIENT}")
```

### Filtrer par client et projet

```python
# Jobs d'un client spécifique
client_jobs = JobRelation.objects.filter(
    CLIENT__icontains="ACME",
    flowr_job_id__isnull=False
)

# Jobs actifs seulement
active_jobs = JobRelation.objects.filter(
    active=True,
    flowr_job_id__isnull=False
)
```

### Statistiques rapides

```python
from django.db.models import Count, Q

# Compter les jobs par statut
stats = JobRelation.objects.aggregate(
    total=Count('id'),
    with_flowr=Count('id', filter=Q(flowr_job_id__isnull=False)),
    active=Count('id', filter=Q(active=True))
)
print(stats)
# {'total': 60000, 'with_flowr': 47000, 'active': 55000}
```

---

## Accès cross-database

### Récupérer les données flowr d'un job

```python
from job_relations.models import JobRelation

job = JobRelation.objects.get(id=12345)

# Méthode 1: Propriété flowr_job
flowr_data = job.flowr_job
if flowr_data:
    print(f"Nom flowr: {flowr_data['name']}")
    print(f"Statut: {flowr_data['status']}")
    print(f"État: {flowr_data['state']}")
    print(f"Créateur ID: {flowr_data['creator']}")
    print(f"Créé le: {flowr_data['created']}")
    print(f"Modifié le: {flowr_data['modified']}")
```

### Vérifier si un job est actif dans flowr

```python
# Méthode simple
if job.is_flowr_active:
    print("Job actif dans flowr")
else:
    print("Job inactif dans flowr")

# Filtrer tous les jobs actifs dans flowr
active_flowr_jobs = []
for job in JobRelation.objects.filter(flowr_job_id__isnull=False):
    if job.is_flowr_active:
        active_flowr_jobs.append(job)

print(f"Jobs actifs dans flowr: {len(active_flowr_jobs)}")
```

### Récupérer les infos du créateur

```python
# Infos du créateur flowr
creator_info = job.get_flowr_creator_info()
if creator_info:
    print(f"Créateur: {creator_info['username']}")
    print(f"ID flowr: {creator_info['id']}")
    print(f"Client ID: {creator_info['client_id']}")
```

---

## Mappings utilisateurs

### Vérifier le mapping d'un job

```python
job = JobRelation.objects.get(id=12345)

# Propriétaire Django (via mapping)
django_owner = job.get_django_owner_info()

if django_owner:
    print(f"Propriétaire Django:")
    print(f"  - Username: {django_owner['username']}")
    print(f"  - ID: {django_owner['id']}")
    print(f"  - Email: {django_owner['email']}")
    print(f"  - Nom: {django_owner['first_name']} {django_owner['last_name']}")
    print(f"  - Username flowr: {django_owner['flowr_username']}")
else:
    print("Créateur non mappé à un utilisateur Django")
    # Afficher quand même le créateur flowr
    flowr_creator = job.get_flowr_creator_info()
    if flowr_creator:
        print(f"Créateur flowr: {flowr_creator['username']}")
```

### Lister les jobs d'un utilisateur Django

```python
from django.contrib.auth.models import User
from django.db import connections

# Récupérer un utilisateur Django
user = User.objects.get(username="jdoe")

# Trouver son ID flowr via le mapping
with connections['default'].cursor() as cursor:
    cursor.execute("""
        SELECT flowr_user_id 
        FROM user_mapping 
        WHERE django_user_id = %s
    """, [user.id])
    result = cursor.fetchone()
    
    if result:
        flowr_user_id = result[0]
        
        # Trouver tous les jobs créés par cet utilisateur
        user_jobs = JobRelation.objects.filter(flowr_user_id=flowr_user_id)
        print(f"Jobs créés par {user.username}: {user_jobs.count()}")
        
        for job in user_jobs[:10]:  # Premiers 10
            print(f"  - {job.NUMBER}: {job.CLIENT} - {job.PROJECT}")
```

### Statistiques de mapping

```python
from django.db import connections

with connections['default'].cursor() as cursor:
    # Total de mappings
    cursor.execute("SELECT COUNT(*) FROM user_mapping")
    total_mappings = cursor.fetchone()[0]
    print(f"Total mappings utilisateurs: {total_mappings}")
    
    # Jobs avec créateur mappé
    cursor.execute("""
        SELECT COUNT(DISTINCT j.id)
        FROM Jobs j
        INNER JOIN user_mapping um ON j.flowr_user_id = um.flowr_user_id
        WHERE j.flowr_job_id IS NOT NULL
    """)
    mapped_jobs = cursor.fetchone()[0]
    print(f"Jobs avec créateur mappé: {mapped_jobs}")
    
    # Top 10 créateurs
    cursor.execute("""
        SELECT u.username, COUNT(j.id) as job_count
        FROM Jobs j
        INNER JOIN user_mapping um ON j.flowr_user_id = um.flowr_user_id
        INNER JOIN auth_user u ON um.django_user_id = u.id
        WHERE j.flowr_job_id IS NOT NULL
        GROUP BY u.username
        ORDER BY job_count DESC
        LIMIT 10
    """)
    print("\nTop 10 créateurs de jobs:")
    for username, count in cursor.fetchall():
        print(f"  {username}: {count} jobs")
```

---

## Interface Admin

### Personnaliser l'affichage dans l'admin

```python
# Dans job_relations/admin.py

from django.contrib import admin
from .models import JobRelation

@admin.register(JobRelation)
class JobRelationAdmin(admin.ModelAdmin):
    # Colonnes personnalisées
    list_display = ('id', 'NUMBER', 'CLIENT', 'PROJECT', 
                    'flowr_job_id', 'active', 'flowr_status_badge', 
                    'owner_badge')
    
    def flowr_status_badge(self, obj):
        """Badge coloré pour le statut flowr"""
        if not obj.flowr_job_id:
            return "❌ No Mapping"
        
        flowr_data = obj.flowr_job
        if not flowr_data:
            return "⚠️ Not Found"
        
        if flowr_data.get('state'):
            return "✅ Active"
        else:
            return "🔴 Inactive"
    
    flowr_status_badge.short_description = 'Flowr Status'
    
    def owner_badge(self, obj):
        """Badge pour le propriétaire"""
        owner = obj.get_django_owner_info()
        if owner:
            return f"👤 {owner['username']}"
        
        creator = obj.get_flowr_creator_info()
        if creator:
            return f"🔗 {creator['username']} (unmapped)"
        
        return "❓ Unknown"
    
    owner_badge.short_description = 'Owner'
```

---

## Vues Django

### Vue pour afficher les jobs d'un utilisateur

```python
# Dans votre views.py

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from job_relations.models import JobRelation
from django.db import connections

@login_required
def my_jobs(request):
    """Afficher les jobs de l'utilisateur connecté"""
    
    # Trouver l'ID flowr de l'utilisateur
    with connections['default'].cursor() as cursor:
        cursor.execute("""
            SELECT flowr_user_id 
            FROM user_mapping 
            WHERE django_user_id = %s
        """, [request.user.id])
        result = cursor.fetchone()
    
    if result:
        flowr_user_id = result[0]
        jobs = JobRelation.objects.filter(
            flowr_user_id=flowr_user_id,
            flowr_job_id__isnull=False
        ).order_by('-id')
        
        # Enrichir avec les données flowr
        enriched_jobs = []
        for job in jobs:
            flowr_data = job.flowr_job
            enriched_jobs.append({
                'job': job,
                'flowr_status': flowr_data.get('status') if flowr_data else None,
                'is_active': job.is_flowr_active
            })
    else:
        enriched_jobs = []
    
    context = {
        'jobs': enriched_jobs,
        'total_jobs': len(enriched_jobs)
    }
    
    return render(request, 'my_jobs.html', context)
```

### API endpoint pour les données flowr

```python
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from job_relations.models import JobRelation

@require_GET
def job_flowr_data(request, job_id):
    """API endpoint pour récupérer les données flowr d'un job"""
    try:
        job = JobRelation.objects.get(id=job_id)
        
        flowr_data = job.flowr_job
        creator_info = job.get_flowr_creator_info()
        owner_info = job.get_django_owner_info()
        
        return JsonResponse({
            'success': True,
            'job': {
                'id': job.id,
                'number': job.NUMBER,
                'client': job.CLIENT,
                'project': job.PROJECT,
            },
            'flowr': flowr_data,
            'creator': creator_info,
            'owner': owner_info,
            'is_active': job.is_flowr_active
        })
    
    except JobRelation.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Job not found'
        }, status=404)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
```

---

## Scripts utilitaires

### Script pour synchroniser les statuts

```python
# sync_flowr_status.py

from job_relations.models import JobRelation

def sync_flowr_status():
    """Synchronise les statuts actifs avec flowr"""
    
    jobs = JobRelation.objects.filter(flowr_job_id__isnull=False)
    
    updated = 0
    for job in jobs:
        flowr_active = job.is_flowr_active
        
        if job.active != flowr_active:
            print(f"Job {job.NUMBER}: active={job.active} → flowr_active={flowr_active}")
            # Note: Ne pas mettre à jour automatiquement, juste logger
            # job.active = flowr_active
            # job.save()
            updated += 1
    
    print(f"\nJobs avec différences de statut: {updated}")

if __name__ == '__main__':
    sync_flowr_status()
```

### Script pour exporter les jobs avec données flowr

```python
# export_jobs_with_flowr.py

import csv
from job_relations.models import JobRelation

def export_jobs_to_csv(filename='jobs_with_flowr.csv'):
    """Exporte les jobs avec leurs données flowr en CSV"""
    
    jobs = JobRelation.objects.filter(flowr_job_id__isnull=False)
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow([
            'Job ID', 'Number', 'Client', 'Project', 'Active',
            'Flowr Job ID', 'Flowr Name', 'Flowr Status', 'Flowr Active',
            'Creator Username', 'Owner Django Username'
        ])
        
        # Data
        for job in jobs:
            flowr_data = job.flowr_job
            creator = job.get_flowr_creator_info()
            owner = job.get_django_owner_info()
            
            writer.writerow([
                job.id,
                job.NUMBER,
                job.CLIENT,
                job.PROJECT,
                job.active,
                job.flowr_job_id,
                flowr_data.get('name') if flowr_data else '',
                flowr_data.get('status') if flowr_data else '',
                flowr_data.get('state') if flowr_data else '',
                creator.get('username') if creator else '',
                owner.get('username') if owner else ''
            ])
    
    print(f"Exported {jobs.count()} jobs to {filename}")

if __name__ == '__main__':
    export_jobs_to_csv()
```

### Script pour identifier les jobs orphelins

```python
# find_orphan_jobs.py

from job_relations.models import JobRelation

def find_orphan_jobs():
    """Trouve les jobs avec flowr_job_id qui n'existent plus dans flowr"""
    
    jobs = JobRelation.objects.filter(flowr_job_id__isnull=False)
    
    orphans = []
    for job in jobs:
        flowr_data = job.flowr_job
        if not flowr_data:
            orphans.append(job)
    
    print(f"Jobs orphelins trouvés: {len(orphans)}")
    
    for job in orphans[:20]:  # Premiers 20
        print(f"  Job {job.id}: {job.NUMBER} - flowr_job_id={job.flowr_job_id} (introuvable)")
    
    return orphans

if __name__ == '__main__':
    find_orphan_jobs()
```

---

## 🔧 Commandes management

### Utiliser depuis le terminal

```bash
# Créer les mappings
python manage.py create_user_mappings

# Dry-run
python manage.py create_user_mappings --dry-run

# Tester le système
python manage.py test_cross_database
```

### Utiliser dans le code

```python
from django.core.management import call_command

# Créer les mappings
call_command('create_user_mappings')

# Tester
call_command('test_cross_database')
```

---

## 💡 Tips & Tricks

### Cache des données flowr pour performance

```python
from django.core.cache import cache

def get_flowr_job_cached(job_id, flowr_job_id):
    """Récupère les données flowr avec cache"""
    cache_key = f'flowr_job_{flowr_job_id}'
    
    # Vérifier le cache
    cached_data = cache.get(cache_key)
    if cached_data:
        return cached_data
    
    # Sinon, requête DB
    job = JobRelation.objects.get(id=job_id)
    flowr_data = job.flowr_job
    
    # Mettre en cache pour 1 heure
    if flowr_data:
        cache.set(cache_key, flowr_data, 3600)
    
    return flowr_data
```

### Requêtes optimisées en masse

```python
from django.db import connections

def get_all_flowr_data_bulk(job_ids):
    """Récupère les données flowr pour plusieurs jobs en une requête"""
    
    jobs = JobRelation.objects.filter(id__in=job_ids)
    flowr_ids = [j.flowr_job_id for j in jobs if j.flowr_job_id]
    
    if not flowr_ids:
        return {}
    
    # Requête unique pour tous les jobs flowr
    with connections['flowr_db'].cursor() as cursor:
        placeholders = ','.join(['%s'] * len(flowr_ids))
        cursor.execute(f"""
            SELECT id, creator, status, state, name, job_number
            FROM job 
            WHERE id IN ({placeholders})
        """, flowr_ids)
        
        results = {}
        for row in cursor.fetchall():
            results[row[0]] = {
                'id': row[0],
                'creator': row[1],
                'status': row[2],
                'state': row[3],
                'name': row[4],
                'job_number': row[5]
            }
        
        return results
```

---

Pour plus d'informations, consultez:
- `README.md` - Documentation complète
- `INSTALLATION.md` - Guide d'installation
- `QUICKSTART.md` - Démarrage rapide

