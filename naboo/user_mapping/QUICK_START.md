# User Mapping - Guide de Démarrage Rapide

## 🚀 Installation en 5 étapes

### 1. Créer la base de données

```bash
python manage.py migrate user_mapping
```

### 2. Ajouter les colonnes à la table Jobs

```bash
mysql -h localhost -P 5506 -u naboo_staging -pnaboo_staging naboo_staging < user_mapping/migrations/add_flowr_fields_to_jobs.sql
```

### 3. Préparer les fichiers SQL

Placez vos fichiers `users.sql` et `job_1.sql` dans le dossier dédié :

```bash
user_mapping/data/users.sql
user_mapping/data/job_1.sql
```

**Format users.sql :**
```sql
INSERT INTO users VALUES (1, 'username', ...);
```

**Format job_1.sql :**
```sql
INSERT INTO job_1 VALUES (101, 'data', 'data', 1, ...);  -- 1 = creator_id
```

Voir `user_mapping/users.sql.example` et `user_mapping/job_1.sql.example` pour des exemples complets.

> 💡 **Note** : Vous pouvez aussi les placer à la racine du projet, mais `user_mapping/data/` est recommandé pour mieux organiser les imports.

### 4. Créer les mappings

```bash
# Prévisualiser
python manage.py create_user_mappings --sql-file user_mapping/data/users.sql --dry-run

# Créer
python manage.py create_user_mappings --sql-file user_mapping/data/users.sql

# Résultat : utilisateurs Django ↔ utilisateurs flowr
```

### 5. Mettre à jour les Jobs

```bash
# Prévisualiser
python manage.py update_jobs_mappings --sql-file user_mapping/data/job_1.sql --dry-run

# Mettre à jour
python manage.py update_jobs_mappings --sql-file user_mapping/data/job_1.sql

# Résultat : Jobs.flowr_job_id et Jobs.flowr_user_id remplis
```

## ✅ Vérification

### Dans l'admin Django

```bash
python manage.py runserver
# → http://localhost:8000/admin/
# → Users : colonne "Flowr User ID" visible
# → User Mappings : section dédiée
```

### En ligne de commande

```bash
python manage.py shell
```

```python
# Vérifier les mappings
from user_mapping.models import UserMapping
print(f'Total mappings: {UserMapping.objects.count()}')

# Vérifier les Jobs
from django.db import connection
cursor = connection.cursor()
cursor.execute('SELECT COUNT(*) FROM Jobs WHERE flowr_user_id IS NOT NULL')
print(f'Jobs mappés: {cursor.fetchone()[0]}')
```

## 🔄 Réversion (si nécessaire)

```bash
# Réinitialiser les Jobs
python manage.py revert_jobs_mapping --no-confirm

# Supprimer les mappings
python manage.py revert_user_mapping --no-confirm

# Supprimer les colonnes de Jobs (optionnel)
mysql -h localhost -P 5506 -u naboo_staging -pnaboo_staging naboo_staging < user_mapping/migrations/revert_flowr_fields_from_jobs.sql
```

## 📚 Documentation complète

Voir `README.md` pour la documentation complète incluant :
- Cas d'usage avancés
- Détails techniques
- Dépannage
- Options de ligne de commande

## ⚠️ Important

1. **Toujours utiliser `--dry-run` en premier** pour prévisualiser
2. Les fichiers SQL doivent être au format attendu (voir exemples)
3. La table Jobs a `managed = False` → migrations SQL manuelles
4. Le matching des usernames est case-insensitive

## 🎯 Commandes principales

```bash
# Créer les mappings utilisateurs
python manage.py create_user_mappings [--sql-file users.sql] [--dry-run]

# Mettre à jour les Jobs
python manage.py update_jobs_mappings [--sql-file job_1.sql] [--dry-run] [--batch-size 100]

# Réverter les mappings
python manage.py revert_user_mapping [--dry-run] [--no-confirm]

# Réverter les Jobs
python manage.py revert_jobs_mapping [--dry-run] [--no-confirm]
```

---

**Temps estimé** : 10-15 minutes pour une installation complète  
**Prérequis** : Fichiers `users.sql` et `job_1.sql` au bon format

