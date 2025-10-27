# Quick Start Guide - Cross-Database Setup

Guide de mise en route rapide pour le système cross-database.

## 🚀 Setup en 5 minutes

### 1. Démarrer Docker

```bash
cd /Users/JMSA/PycharmProjects/PythonProject/naboo
docker-compose up -d
```

### 2. Importer flowr_db

```bash
# Import depuis le Desktop
gunzip -c ~/Desktop/flowr_prod.sql.gz | docker exec -i naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db
```

### 3. Tester la connexion

```bash
python manage.py test_cross_database
```

### 4. Créer les mappings utilisateurs

```bash
python manage.py create_user_mappings
```

### 5. C'est prêt! 🎉

Testez dans le shell Django:

```bash
python manage.py shell
```

```python
from job_relations.models import JobRelation

# Récupérer un job
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()

# Voir les données flowr
print(job.flowr_job)

# Voir le propriétaire
print(job.get_django_owner_info())
```

Ou dans l'admin:

```bash
python manage.py runserver
# Ouvrir http://localhost:8000/admin/job_relations/
```

## 🔧 Commandes utiles

```bash
# Tester tout le système
python manage.py test_cross_database

# Recréer les mappings
python manage.py create_user_mappings

# Vérifier la config
python manage.py check

# Voir les tables flowr
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SHOW TABLES;"
```

## 📚 Documentation complète

- `INSTALLATION.md` - Guide d'installation détaillé
- `README.md` - Documentation complète de l'API
- `/Users/JMSA/Downloads/naboo_fowr_job_cross_reference/CROSS_DATABASE_SETUP_PROMPT.md` - Référence technique

## ⚠️ Problèmes courants

**Import flowr_db échoue?**
```bash
docker-compose restart flowr_db
```

**Connexion refusée?**
```bash
docker ps  # Vérifier que naboo-flowr_db-1 est running
```

**Table user_mapping n'existe pas?**
```bash
python manage.py create_user_mappings
```

## 🎯 Prochaines étapes

1. Explorez l'interface admin: `/admin/job_relations/`
2. Testez les requêtes cross-database dans le shell
3. Lisez la doc complète dans `README.md`

