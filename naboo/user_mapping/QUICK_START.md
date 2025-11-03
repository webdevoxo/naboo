# User Mapping - Guide de Démarrage Rapide

## 🚀 Installation en 3 étapes

### 1. Créer la base de données

```bash
python manage.py migrate user_mapping
```

### 2. Préparer le fichier SQL

Placez votre fichier `users.sql` dans le dossier dédié :

```bash
user_mapping/data/users.sql
```

**Format users.sql :**
```sql
INSERT INTO users VALUES (1, 'username', ...);
```

Voir `user_mapping/users.sql.example` pour un exemple complet.

> 💡 **Note** : Vous pouvez aussi le placer à la racine du projet, mais `user_mapping/data/` est recommandé pour mieux organiser les imports.

### 3. Créer les mappings

```bash
# Prévisualiser
python manage.py create_user_mappings --sql-file user_mapping/data/users.sql --dry-run

# Créer
python manage.py create_user_mappings --sql-file user_mapping/data/users.sql

# Résultat : utilisateurs Django ↔ utilisateurs flowr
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

# Tester l'accès cross-database
from django.db import connections
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("SELECT COUNT(*) FROM job WHERE state = 1")
    print(f"Jobs actifs dans flowr: {cursor.fetchone()[0]}")
```

## 🔄 Réversion (si nécessaire)

```bash
# Supprimer les mappings
python manage.py revert_user_mapping --no-confirm
```

## 📚 Documentation complète

Voir `README.md` pour la documentation complète incluant :
- Cas d'usage avancés
- Détails techniques
- Dépannage
- Options de ligne de commande

## ⚠️ Important

1. **Toujours utiliser `--dry-run` en premier** pour prévisualiser
2. Le fichier SQL doit être au format attendu (voir exemples)
3. Le matching des usernames est case-insensitive
4. Les jobs sont lus directement depuis flowr_db via accès cross-database

## 🎯 Commandes principales

```bash
# Créer les mappings utilisateurs
python manage.py create_user_mappings [--sql-file users.sql] [--dry-run]

# Réverter les mappings
python manage.py revert_user_mapping [--dry-run] [--no-confirm]
```

---

**Temps estimé** : 5 minutes pour une installation complète  
**Prérequis** : Fichier `users.sql` au bon format

