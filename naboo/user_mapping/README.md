# User Mapping - Documentation

Cette app Django permet de créer des mappings réversibles entre les utilisateurs Django et les utilisateurs flowr, ainsi que de mettre à jour la table Jobs avec les informations de créateur depuis flowr.

## 📋 Vue d'ensemble

L'app `user_mapping` fournit :
- Un modèle `UserMapping` pour mapper les utilisateurs Django ↔ flowr
- Des commandes de management pour automatiser le mapping
- Une interface admin Django pour visualiser et gérer les mappings
- Des opérations entièrement réversibles

## 🗂️ Structure

```
user_mapping/
├── models.py                    # Modèle UserMapping
├── admin.py                     # Configuration admin Django
├── management/
│   └── commands/
│       ├── create_user_mappings.py      # Créer les mappings utilisateurs
│       ├── update_jobs_mappings.py      # Mettre à jour les Jobs
│       ├── revert_user_mapping.py       # Supprimer les mappings
│       └── revert_jobs_mapping.py       # Réinitialiser les Jobs
├── migrations/
│   ├── add_flowr_fields_to_jobs.sql     # Migration SQL pour Jobs
│   └── revert_flowr_fields_from_jobs.sql # Réversion SQL
└── README.md
```

## 🚀 Installation

### 1. L'app est déjà installée dans `settings.py`

```python
INSTALLED_APPS = [
    # ...
    'user_mapping.apps.UserMappingConfig',
    # ...
]
```

### 2. Créer la table UserMapping

```bash
python manage.py makemigrations user_mapping
python manage.py migrate user_mapping
```

### 3. Ajouter les colonnes à la table Jobs

⚠️ **Important**: La table Jobs a `managed = False`, donc vous devez exécuter la migration SQL manuellement.

```bash
# Se connecter à MySQL
mysql -h localhost -P 5506 -u naboo_staging -p naboo_staging

# Exécuter le script de migration
source user_mapping/migrations/add_flowr_fields_to_jobs.sql
```

Ou en une ligne :
```bash
mysql -h localhost -P 5506 -u naboo_staging -pnaboo_staging naboo_staging < user_mapping/migrations/add_flowr_fields_to_jobs.sql
```

## 📝 Utilisation

### Étape 1 : Préparer les fichiers SQL

Placez les fichiers `users.sql` et `job_1.sql` dans le répertoire racine du projet (ou spécifiez le chemin avec `--sql-file`).

**Format attendu pour `users.sql` :**
```sql
INSERT INTO users VALUES (1, 'john.doe', ...);
INSERT INTO users VALUES (2, 'jane.smith', ...);
```

**Format attendu pour `job_1.sql` :**
```sql
INSERT INTO job_1 VALUES (101, 'data1', 'data2', 1, ...);  -- 1 = creator_id
INSERT INTO job_1 VALUES (102, 'data1', 'data2', 2, ...);  -- 2 = creator_id
```

### Étape 2 : Créer les mappings utilisateurs

```bash
# Mode dry-run (prévisualisation)
python manage.py create_user_mappings --dry-run

# Exécution réelle
python manage.py create_user_mappings

# Avec un fichier SQL personnalisé
python manage.py create_user_mappings --sql-file=/path/to/users.sql
```

**Résultat attendu :**
```
Lecture du fichier: users.sql
Trouvé 150 utilisateurs flowr
  ✓ Mapping créé: john.doe → flowr:1
  ✓ Mapping créé: jane.smith → flowr:2
  ⚠ Utilisateur Django non trouvé pour: old.user
  
=== Résultats ===
Mappings créés: 125
Utilisateurs ignorés: 25
Erreurs: 0
```

### Étape 3 : Mettre à jour les Jobs

```bash
# Mode dry-run
python manage.py update_jobs_mappings --dry-run

# Exécution réelle
python manage.py update_jobs_mappings

# Avec fichier personnalisé et taille de lot
python manage.py update_jobs_mappings --sql-file=/path/to/job_1.sql --batch-size=200
```

**Résultat attendu :**
```
Lecture du fichier: job_1.sql
Trouvé 500 jobs avec créateurs
  ✓ Job 101 mis à jour avec flowr_user_id: 1
  ✓ Job 102 mis à jour avec flowr_user_id: 2
  
=== Résultats ===
Jobs mis à jour: 500
Jobs ignorés: 0
Erreurs: 0
```

## 🔄 Réversion

### Supprimer tous les mappings utilisateurs

```bash
# Dry-run
python manage.py revert_user_mapping --dry-run

# Exécution avec confirmation
python manage.py revert_user_mapping

# Sans confirmation
python manage.py revert_user_mapping --no-confirm
```

### Réinitialiser les flowr_user_id dans Jobs

```bash
# Dry-run
python manage.py revert_jobs_mapping --dry-run

# Exécution avec confirmation
python manage.py revert_jobs_mapping

# Sans confirmation
python manage.py revert_jobs_mapping --no-confirm
```

### Supprimer les colonnes de la table Jobs

```bash
mysql -h localhost -P 5506 -u naboo_staging -pnaboo_staging naboo_staging < user_mapping/migrations/revert_flowr_fields_from_jobs.sql
```

## 👀 Interface Admin Django

### Accéder à l'admin

```bash
python manage.py runserver
# Ouvrir http://localhost:8000/admin/
```

### Fonctionnalités admin

1. **Liste des Users** : Affiche maintenant une colonne "Flowr User ID"
2. **Édition User** : Section inline pour voir/éditer le mapping flowr
3. **Section User Mappings** : Gestion dédiée des mappings avec recherche et filtres

## ✅ Vérification

### Vérifier les mappings utilisateurs

```bash
python manage.py shell
```

```python
from user_mapping.models import UserMapping

# Compter les mappings
print(f'Total mappings: {UserMapping.objects.count()}')

# Voir quelques exemples
for mapping in UserMapping.objects.all()[:5]:
    print(mapping)

# Chercher un mapping spécifique
mapping = UserMapping.objects.filter(user__username='john.doe').first()
if mapping:
    print(f'{mapping.user.username} → flowr:{mapping.flowr_user_id}')
```

### Vérifier les Jobs

```bash
python manage.py shell
```

```python
from django.db import connection

cursor = connection.cursor()

# Compter les jobs avec flowr_user_id
cursor.execute('SELECT COUNT(*) FROM Jobs WHERE flowr_user_id IS NOT NULL')
print(f'Jobs avec flowr_user_id: {cursor.fetchone()[0]}')

# Voir quelques exemples
cursor.execute('''
    SELECT id, number, flowr_job_id, flowr_user_id 
    FROM Jobs 
    WHERE flowr_user_id IS NOT NULL 
    LIMIT 5
''')
for row in cursor.fetchall():
    print(f'Job {row[0]} ({row[1]}): flowr_job_id={row[2]}, flowr_user_id={row[3]}')
```

## 🎯 Cas d'usage

### Scénario complet

```bash
# 1. Créer la table UserMapping
python manage.py migrate user_mapping

# 2. Ajouter les colonnes à Jobs
mysql -h localhost -P 5506 -u naboo_staging -pnaboo_staging naboo_staging < user_mapping/migrations/add_flowr_fields_to_jobs.sql

# 3. Créer les mappings (dry-run d'abord)
python manage.py create_user_mappings --dry-run
python manage.py create_user_mappings

# 4. Mettre à jour les Jobs (dry-run d'abord)
python manage.py update_jobs_mappings --dry-run
python manage.py update_jobs_mappings

# 5. Vérifier dans l'admin
python manage.py runserver
# → http://localhost:8000/admin/

# 6. Si besoin de réverser :
python manage.py revert_jobs_mapping --no-confirm
python manage.py revert_user_mapping --no-confirm
```

## 🔍 Détails techniques

### Modèle UserMapping

```python
class UserMapping(models.Model):
    user = models.OneToOneField(User, ...)           # Relation 1-to-1
    flowr_user_id = models.IntegerField(...)         # ID flowr
    flowr_username = models.CharField(...)           # Username flowr
    created_at = models.DateTimeField(...)           # Date création
    updated_at = models.DateTimeField(...)           # Date modification
```

### Champs ajoutés au modèle Jobs

```python
flowr_job_id = models.IntegerField(...)    # ID du job dans flowr
flowr_user_id = models.IntegerField(...)   # ID du créateur dans flowr
```

### Regex utilisés

- **users.sql** : `r'\((\d+),\s*\'([^\']+)\','`
  - Capture : `(id, username)`
  
- **job_1.sql** : `r'\((\d+),\s*[^,]*,\s*[^,]*,\s*(\d+),'`
  - Capture : `(job_id, creator_id)` (4ème champ)

## ⚠️ Points d'attention

1. **Managed = False** : Le modèle Jobs a `managed = False`, donc les migrations Django ne fonctionnent pas. Utilisez les scripts SQL manuellement.

2. **Matching case-insensitive** : Le matching des usernames est case-insensitive (`username__iexact`).

3. **Transactions** : Toutes les opérations utilisent des transactions pour garantir la cohérence des données.

4. **Batch processing** : La mise à jour des Jobs se fait par lots (défaut : 100) pour de meilleures performances.

5. **Dry-run** : Utilisez toujours `--dry-run` en premier pour vérifier ce qui sera fait.

## 🐛 Dépannage

### Erreur : "Column 'flowr_user_id' doesn't exist"

→ Vous n'avez pas exécuté la migration SQL. Voir section "Installation".

### Aucun mapping créé

→ Vérifiez que les usernames dans Django correspondent à ceux dans flowr (case-insensitive).

### Jobs non mis à jour

→ Vérifiez que les user mappings ont été créés en premier avec `create_user_mappings`.

## 📞 Support

Pour toute question ou problème, consultez :
- Le code dans `user_mapping/management/commands/`
- Les logs des commandes de management
- L'interface admin Django

---

**Auteur** : Généré pour le projet NABOO  
**Date** : Octobre 2025  
**Version** : 1.0



