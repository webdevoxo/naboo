# 📝 Aide-Mémoire - Système Cross-Database

Guide rapide des commandes les plus utiles pour travailler avec le système cross-database.

## 🚀 Démarrage rapide

```bash
# Toujours faire ces 2 commandes en premier!
cd /Users/JMSA/PycharmProjects/PythonProject/naboo
source venv/bin/activate

# Vous êtes prêt! Le prompt devrait afficher (venv)
```

## 🔧 Commandes Django essentielles

```bash
# Lancer le serveur de développement
python manage.py runserver
# → http://localhost:8000/admin/

# Shell Django interactif
python manage.py shell

# Tester le système cross-database
python manage.py test_cross_database

# Vérifier la configuration
python manage.py check
```

## 🐳 Commandes Docker

```bash
# Voir les conteneurs actifs
docker ps

# Logs en temps réel
cd /Users/JMSA/PycharmProjects/PythonProject
docker-compose logs -f flowr_db

# Redémarrer les conteneurs
docker-compose restart

# Arrêter les conteneurs
docker-compose down

# Démarrer les conteneurs
docker-compose up -d

# Accès direct à la base flowr_db
docker exec -it pythonproject-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db
```

## 💡 Exemples Shell Django

### Basiques

```python
# Dans le shell: python manage.py shell

from job_relations.models import JobRelation

# Récupérer un job
job = JobRelation.objects.get(id=125479)
print(job.NUMBER)
print(job.CLIENT)

# Récupérer premier job avec flowr mapping
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()
print(f"Job: {job.NUMBER}")
print(f"Flowr ID: {job.flowr_job_id}")
```

### Cross-Database

```python
# Accéder aux données flowr
flowr_data = job.flowr_job
if flowr_data:
    print(flowr_data['name'])
    print(flowr_data['status'])
    print(flowr_data['state'])

# Vérifier si actif
if job.is_flowr_active:
    print("Job actif dans flowr")

# Info créateur
creator = job.get_flowr_creator_info()
if creator:
    print(f"Créateur: {creator['username']}")

# Propriétaire Django
owner = job.get_django_owner_info()
if owner:
    print(f"Owner: {owner['username']}")
```

### Recherches

```python
# Jobs d'un client
jobs = JobRelation.objects.filter(
    CLIENT__icontains="Express"
)
print(f"Trouvé {jobs.count()} jobs")

# Jobs avec flowr mapping
jobs = JobRelation.objects.filter(
    flowr_job_id__isnull=False
)

# Jobs actifs
jobs = JobRelation.objects.filter(active=True)

# Combinaisons
jobs = JobRelation.objects.filter(
    CLIENT__icontains="Express",
    active=True,
    flowr_job_id__isnull=False
)
```

### Statistiques

```python
from django.db.models import Count, Q

# Compter
total = JobRelation.objects.count()
with_flowr = JobRelation.objects.filter(flowr_job_id__isnull=False).count()
print(f"Total: {total}, Avec flowr: {with_flowr}")

# Statistiques agrégées
stats = JobRelation.objects.aggregate(
    total=Count('id'),
    with_flowr=Count('id', filter=Q(flowr_job_id__isnull=False)),
    active=Count('id', filter=Q(active=True))
)
print(stats)
```

### Boucles

```python
# Parcourir les jobs
for job in JobRelation.objects.filter(flowr_job_id__isnull=False)[:10]:
    print(f"{job.NUMBER}: {job.CLIENT}")
    if job.is_flowr_active:
        print("  → Actif dans flowr")
```

## 📊 Requêtes SQL directes

```python
from django.db import connections

# Query sur flowr_db
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("SELECT COUNT(*) FROM job")
    count = cursor.fetchone()[0]
    print(f"Jobs dans flowr: {count}")

# Query sur naboo_staging
with connections['default'].cursor() as cursor:
    cursor.execute("SELECT COUNT(*) FROM Jobs WHERE flowr_job_id IS NOT NULL")
    count = cursor.fetchone()[0]
    print(f"Jobs avec flowr mapping: {count}")
```

## 🗄️ Accès direct aux bases

### Naboo Staging

```bash
# Via Docker (depuis n'importe où)
docker exec -it pythonproject-db-1 mariadb -u naboo_staging -pnaboo_staging naboo_staging

# Dans MariaDB:
SHOW TABLES;
SELECT COUNT(*) FROM Jobs;
SELECT * FROM Jobs LIMIT 10;
exit;
```

### Flowr DB

```bash
# Via Docker (depuis n'importe où)
docker exec -it pythonproject-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db

# Dans MariaDB:
SHOW TABLES;
SELECT COUNT(*) FROM job;
SELECT COUNT(*) FROM users;
SELECT * FROM job LIMIT 10;
exit;
```

## 🔍 Vérifications système

```bash
# Vérifier que Docker tourne
docker ps

# Vérifier Django
source venv/bin/activate
python manage.py check

# Tester cross-database
python manage.py test_cross_database

# Vérifier les connexions DB
python manage.py dbshell --database=default  # naboo_staging
python manage.py dbshell --database=flowr_db  # flowr_db
```

## 🎨 Interface Admin

```bash
# Lancer le serveur
source venv/bin/activate
python manage.py runserver

# Ouvrir dans le navigateur:
# http://localhost:8000/admin/

# Sections disponibles:
# - Job Relations / Job Relations  → Table Jobs avec cross-DB
# - Job Relations / Flowr Jobs     → Table flowr_db.job (read-only)
```

## 📝 Export de données

```python
import csv

# Exporter jobs en CSV
jobs = JobRelation.objects.filter(flowr_job_id__isnull=False)[:100]

with open('jobs_export.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Number', 'Client', 'Flowr ID', 'Active'])
    
    for job in jobs:
        writer.writerow([
            job.NUMBER,
            job.CLIENT,
            job.flowr_job_id,
            'Yes' if job.is_flowr_active else 'No'
        ])

print("Export terminé: jobs_export.csv")
```

## 🐛 Dépannage rapide

### Problème: Command not found

```bash
# Solution: Activer le venv
cd /Users/JMSA/PycharmProjects/PythonProject/naboo
source venv/bin/activate
```

### Problème: Connection refused

```bash
# Solution: Redémarrer Docker
cd /Users/JMSA/PycharmProjects/PythonProject
docker-compose restart
```

### Problème: Table doesn't exist

```bash
# Vérifier que flowr_db est bien importé
docker exec pythonproject-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SHOW TABLES;"
```

### Problème: ModuleNotFoundError

```bash
# Réinstaller les dépendances
source venv/bin/activate
pip install -r requirements.txt
```

## 📚 Documentation

```bash
# Lire la doc complète
cat SETUP_COMPLET_SUCCESS.md

# Documentation technique
cat job_relations/README.md

# Exemples de code
cat job_relations/EXAMPLES.md

# Architecture
cat job_relations/ARCHITECTURE.md
```

## 🔐 Informations de connexion

### Docker Containers

```
pythonproject-db-1:
  - Port: 5506
  - User: naboo_staging
  - Pass: naboo_staging
  - DB: naboo_staging

pythonproject-flowr_db-1:
  - Port: 5507
  - User: flowr_db
  - Pass: flowr_db
  - DB: flowr_db
```

### Django Settings

```python
# Dans settings.py:
DATABASES = {
    'default': {...},  # naboo_staging
    'flowr_db': {...}  # flowr_db
}
```

## 💾 Sauvegardes

```bash
# Backup flowr_db
docker exec pythonproject-flowr_db-1 mariadb-dump -u flowr_db -pflowr_db flowr_db > backup_flowr_$(date +%Y%m%d).sql

# Backup naboo_staging
docker exec pythonproject-db-1 mariadb-dump -u naboo_staging -pnaboo_staging naboo_staging > backup_naboo_$(date +%Y%m%d).sql
```

## 🎯 Workflow quotidien

```bash
# 1. Ouvrir Terminal
# 2. Aller dans le projet
cd /Users/JMSA/PycharmProjects/PythonProject/naboo

# 3. Activer venv
source venv/bin/activate

# 4. Tester que tout va bien
python manage.py test_cross_database

# 5. Lancer le serveur OU shell
python manage.py runserver  # Pour interface web
# OU
python manage.py shell  # Pour scripts Python

# 6. Quand terminé
deactivate  # Sortir du venv
```

## 🆘 Aide

- **Documentation**: `cat SETUP_COMPLET_SUCCESS.md`
- **Tests**: `python manage.py test_cross_database`
- **Exemples**: `cat job_relations/EXAMPLES.md`
- **Logs**: `docker-compose logs -f flowr_db`

---

**Version**: 1.0  
**Dernière mise à jour**: 23 octobre 2025  
**Status**: ✅ Production Ready

**Astuce**: Gardez ce fichier ouvert dans un terminal pour référence rapide!

