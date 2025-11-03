# User Mapping - Guide de Démarrage Rapide

## 🚀 Installation en 2 étapes

### 1. Créer la base de données

```bash
python manage.py migrate user_mapping
```

### 2. Créer les mappings

Les utilisateurs sont automatiquement récupérés depuis `flowr_db` :

```bash
# Prévisualiser
python manage.py create_user_mappings --dry-run

# Créer (tous les utilisateurs)
python manage.py create_user_mappings

# Créer (utilisateurs actifs uniquement)
python manage.py create_user_mappings --active-only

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
2. Le matching des usernames est case-insensitive
3. Les utilisateurs et jobs sont lus directement depuis flowr_db via accès cross-database
4. La base de données `flowr_db` doit être accessible

## 🎯 Commandes principales

```bash
# Créer les mappings utilisateurs (depuis flowr_db)
python manage.py create_user_mappings [--dry-run] [--active-only]

# Réverter les mappings
python manage.py revert_user_mapping [--dry-run] [--no-confirm]
```

---

**Temps estimé** : 2 minutes pour une installation complète  
**Prérequis** : Connexion à la base `flowr_db` configurée

