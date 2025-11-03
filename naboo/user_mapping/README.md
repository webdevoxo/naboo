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
│       └── revert_user_mapping.py       # Supprimer les mappings
├── migrations/
│   └── 0001_initial.py                  # Migration pour UserMapping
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

### 3. Vérifier la table Jobs

Assurez-vous que votre table Jobs contient la colonne `flowr_job_id` pour le mapping avec flowr.

```sql
-- Vérifier la structure
DESCRIBE Jobs;
```

## 📝 Utilisation

### Étape 1 : Vérifier la connexion à flowr_db

Assurez-vous que la base de données `flowr_db` est accessible :

```bash
python manage.py shell
>>> from django.db import connections
>>> with connections['flowr_db'].cursor() as cursor:
...     cursor.execute("SELECT COUNT(*) FROM users")
...     print(f"Utilisateurs flowr: {cursor.fetchone()[0]}")
>>> # Si pas d'erreur, c'est bon!
```

### Étape 2 : Créer les mappings utilisateurs

Les utilisateurs sont récupérés automatiquement depuis `flowr_db.users` :

```bash
# Mode dry-run (prévisualisation)
python manage.py create_user_mappings --dry-run

# Exécution réelle (tous les utilisateurs)
python manage.py create_user_mappings

# Mapper uniquement les utilisateurs actifs
python manage.py create_user_mappings --active-only
```

**Résultat attendu :**
```
Connexion à flowr_db...
Trouvé 150 utilisateurs flowr
  ✓ Mapping créé: john.doe → flowr:1
  ✓ Mapping créé: jane.smith → flowr:2
  ⚠ Utilisateur Django non trouvé pour: old.user
  
=== Résultats ===
Mappings créés: 125
Utilisateurs ignorés: 25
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

### Tester l'accès cross-database

```bash
python manage.py shell
```

```python
from django.db import connections

# Test connexion à flowr_db
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("SELECT COUNT(*) FROM job WHERE state = 1")
    print(f"Jobs actifs dans flowr: {cursor.fetchone()[0]}")
    
# Vérifier un mapping utilisateur et récupérer ses jobs
from user_mapping.models import UserMapping

mapping = UserMapping.objects.first()
if mapping:
    print(f"\nMapping: {mapping}")
    with connections['flowr_db'].cursor() as cursor:
        cursor.execute("""
            SELECT id, job_number, name 
            FROM job 
            WHERE creator = %s AND state = 1
            LIMIT 5
        """, [mapping.flowr_user_id])
        for row in cursor.fetchall():
            print(f"  Job {row[0]}: {row[1]} - {row[2]}")
```

## 🎯 Cas d'usage

### Scénario complet

```bash
# 1. Créer la table UserMapping
python manage.py migrate user_mapping

# 2. Vérifier la connexion à flowr_db
python manage.py shell
>>> from django.db import connections
>>> connections['flowr_db'].cursor()
>>> # Si pas d'erreur, c'est bon!

# 3. Créer les mappings (dry-run d'abord)
python manage.py create_user_mappings --dry-run
python manage.py create_user_mappings

# 4. Vérifier dans l'admin
python manage.py runserver
# → http://localhost:8000/admin/

# 5. Tester l'accès aux jobs flowr
python manage.py shell
# Voir les exemples de vérification ci-dessus

# 6. Si besoin de réverser :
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

### Champ dans le modèle Jobs

```python
flowr_job_id = models.IntegerField(...)    # ID du job dans flowr
```

### Source des données

- **flowr_db.users** : Table utilisateurs de Flowr
  - Query : `SELECT id, username FROM users ORDER BY username`
  - Option `--active-only` : Ajoute filtre `WHERE is_active = 1`

## ⚠️ Points d'attention

1. **Cross-Database** : Les utilisateurs et jobs sont lus directement depuis flowr_db.

2. **Matching case-insensitive** : Le matching des usernames est case-insensitive (`username__iexact`).

3. **Transactions** : Toutes les opérations utilisent des transactions pour garantir la cohérence des données.

4. **Dry-run** : Utilisez toujours `--dry-run` en premier pour vérifier ce qui sera fait.

5. **Connexion requise** : La base de données `flowr_db` doit être accessible et configurée dans `settings.py`.

## 🐛 Dépannage

### Aucun mapping créé

→ Vérifiez que les usernames dans Django correspondent à ceux dans flowr (case-insensitive).

### Pas de jobs dans l'interface bulk entry

→ Vérifiez que l'utilisateur a bien un UserMapping créé et que des jobs existent dans flowr_db avec son flowr_user_id comme creator.

## 📞 Support

Pour toute question ou problème, consultez :
- Le code dans `user_mapping/management/commands/`
- Les logs des commandes de management
- L'interface admin Django

---

**Auteur** : Généré pour le projet NABOO  
**Date** : Octobre 2025  
**Version** : 1.0



