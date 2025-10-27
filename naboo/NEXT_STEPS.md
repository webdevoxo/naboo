# 🚀 Prochaines Étapes - Cross-Database Setup

Le système cross-database a été configuré avec succès! Voici ce que vous devez faire maintenant.

## ✅ Ce qui est fait

- ✅ Configuration des bases de données (naboo_staging + flowr_db)
- ✅ App Django `job_relations` créée
- ✅ Modèles cross-database implémentés
- ✅ Interface Admin configurée
- ✅ Commandes de management créées
- ✅ Documentation complète écrite
- ✅ Scripts d'installation automatisés

## 📋 À faire maintenant

### 1. ⚡ Setup rapide (5 minutes)

```bash
# Option A: Script automatique
./setup_cross_database.sh

# Option B: Manuel
docker-compose up -d
gunzip -c ~/Desktop/flowr_prod.sql.gz | docker exec -i naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db
python manage.py test_cross_database
python manage.py create_user_mappings
```

### 2. ✅ Vérifications

```bash
# Tester la connexion
python manage.py test_cross_database

# Devrait afficher:
#   ✓ naboo_staging: naboo_staging (MariaDB ...)
#   ✓ flowr_db: flowr_db (MariaDB ...)
#   ✓ Jobs table: ~60,000 records
#   ✓ job table: ~47,000 records
#   ✓ users table: ~741 records
```

### 3. 🎯 Premier test

```bash
python manage.py shell
```

```python
from job_relations.models import JobRelation

# Tester l'accès
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()
print(f"Job: {job.NUMBER}")
print(f"Flowr data: {job.flowr_job}")
print(f"Owner: {job.get_django_owner_info()}")
```

Si ça fonctionne → **Succès!** ✅

### 4. 🎨 Interface Admin

```bash
python manage.py runserver
```

Ouvrir: http://localhost:8000/admin/job_relations/

Vous devriez voir:
- Liste des jobs
- Colonne "Flowr Status" avec état en temps réel
- Colonne "Owner" avec mapping utilisateur

## 📚 Documentation disponible

Tous les guides sont dans `/job_relations/`:

```
job_relations/
├── QUICKSTART.md       ⚡ Démarrage rapide (5 min)
├── INSTALLATION.md     📖 Guide détaillé
├── README.md           📘 Documentation API
├── EXAMPLES.md         💡 Exemples de code
└── INDEX.md            📑 Index des fichiers
```

## 🔧 Commandes essentielles

```bash
# Setup complet automatique
./setup_cross_database.sh

# Tester le système
python manage.py test_cross_database

# Créer les mappings utilisateurs
python manage.py create_user_mappings

# Dry-run (voir sans créer)
python manage.py create_user_mappings --dry-run

# Lancer le serveur
python manage.py runserver

# Shell Django
python manage.py shell
```

## 📊 Résultats attendus

Après le setup complet:

```
Database Connections:
  ✓ naboo_staging (port 5506)
  ✓ flowr_db (port 5507)

Tables:
  ✓ naboo_staging.Jobs: ~60,000 jobs
  ✓ flowr_db.job: ~47,000 jobs
  ✓ flowr_db.users: ~741 users

Mappings:
  ✓ Jobs avec flowr_job_id: ~47,000 (79%)
  ✓ User mappings créés: ~236 (31.8%)
  ✓ Jobs avec propriétaire mappé: ~41,000 (88%)
```

## 🎯 Cas d'usage typiques

### Voir les jobs d'un client

```python
from job_relations.models import JobRelation

jobs = JobRelation.objects.filter(
    CLIENT__icontains="ACME",
    flowr_job_id__isnull=False
)

for job in jobs:
    flowr = job.flowr_job
    print(f"{job.NUMBER}: {flowr['name']} - {flowr['status']}")
```

### Trouver les jobs actifs dans flowr

```python
active_jobs = []
for job in JobRelation.objects.filter(flowr_job_id__isnull=False):
    if job.is_flowr_active:
        active_jobs.append(job)

print(f"Jobs actifs: {len(active_jobs)}")
```

### Voir les jobs d'un utilisateur

```python
from django.contrib.auth.models import User
from django.db import connections

user = User.objects.get(username="jdoe")

with connections['default'].cursor() as cursor:
    cursor.execute("""
        SELECT flowr_user_id FROM user_mapping 
        WHERE django_user_id = %s
    """, [user.id])
    result = cursor.fetchone()
    
    if result:
        jobs = JobRelation.objects.filter(flowr_user_id=result[0])
        print(f"Jobs de {user.username}: {jobs.count()}")
```

## 🐛 Problèmes courants

### "Connection refused"
```bash
docker ps  # Vérifier que les conteneurs sont actifs
docker-compose restart
```

### "Table 'job' doesn't exist"
```bash
# Vérifier l'import flowr_db
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SHOW TABLES;"
```

### "user_mapping table not found"
```bash
python manage.py create_user_mappings
```

### "No module named 'pymysql'"
```bash
pip install pymysql
# Ou activer l'environnement virtuel
```

## 📖 Pour aller plus loin

1. **Lire la doc API**: `job_relations/README.md`
2. **Explorer les exemples**: `job_relations/EXAMPLES.md`
3. **Personnaliser l'admin**: Modifier `job_relations/admin.py`
4. **Créer des vues**: Ajouter dans `job_relations/views.py`
5. **Optimiser les requêtes**: Voir section cache dans `EXAMPLES.md`

## 🎉 C'est prêt!

Une fois le setup terminé, vous pouvez:
- ✅ Accéder aux données flowr depuis Django
- ✅ Mapper les créateurs flowr aux users Django
- ✅ Utiliser l'interface admin pour voir les jobs
- ✅ Créer des vues personnalisées
- ✅ Exporter les données avec scripts

## 📞 Aide

- **Quick Start**: `job_relations/QUICKSTART.md`
- **Installation**: `job_relations/INSTALLATION.md`
- **Exemples**: `job_relations/EXAMPLES.md`
- **Test**: `python manage.py test_cross_database`

---

**Bon développement!** 🚀

Fichier créé: {{ date }}

