# Job Relations - Cross-Database Access

Cette app Django permet de gérer les relations cross-database entre `naboo_staging` et `flowr_db`.

## Vue d'ensemble

L'app `job_relations` établit une connexion entre:
- **Base locale** (`naboo_staging`): Table `Jobs` avec le champ `flowr_job_id`
- **Base distante** (`flowr_db`): Tables `job` et `users`

## Configuration

### Bases de données (settings.py)

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'naboo_staging',
        'HOST': 'localhost',
        'PORT': '5506',
        'USER': 'naboo_staging',
        'PASSWORD': 'naboo_staging',
    },
    'flowr_db': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'flowr_db',
        'HOST': 'localhost',
        'PORT': '5507',
        'USER': 'flowr_db',
        'PASSWORD': 'flowr_db',
    }
}
```

## Modèles

### FlowrJob
Représente la table `job` de `flowr_db` (lecture seule).

### JobRelation
Représente la table `Jobs` de `naboo_staging` avec accès cross-database aux données flowr.

## Utilisation

### 1. Créer les mappings utilisateurs

```bash
# Voir ce qui serait créé (dry-run)
python manage.py create_user_mappings --dry-run

# Créer réellement les mappings
python manage.py create_user_mappings
```

### 2. Accéder aux données flowr depuis un job

```python
from job_relations.models import JobRelation

# Récupérer un job avec mapping flowr
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()

# Accéder aux données flowr
flowr_data = job.flowr_job
print(f"Nom du job flowr: {flowr_data['name']}")
print(f"Statut flowr: {flowr_data['status']}")

# Vérifier si le job flowr est actif
if job.is_flowr_active:
    print("Job actif dans flowr")

# Récupérer les infos du créateur flowr
flowr_creator = job.get_flowr_creator_info()
print(f"Créateur flowr: {flowr_creator['username']}")

# Récupérer les infos du propriétaire Django (via mapping)
django_owner = job.get_django_owner_info()
if django_owner:
    print(f"Propriétaire Django: {django_owner['username']}")
else:
    print("Créateur non mappé à un utilisateur Django")
```

### 3. Interface Admin

L'interface admin `/admin/job_relations/` permet de:
- Visualiser les jobs avec leurs mappings flowr
- Voir le statut flowr en temps réel
- Identifier les propriétaires via le mapping utilisateurs
- Filtrer par statut actif, billable, etc.

## Propriétés et Méthodes

### JobRelation

#### Propriétés
- `flowr_job`: Retourne les données du job flowr associé
- `is_flowr_active`: Vérifie si le job flowr est actif

#### Méthodes
- `get_flowr_creator_info()`: Récupère les infos du créateur depuis flowr_db.users
- `get_django_owner_info()`: Récupère les infos du propriétaire Django via user_mapping

## Table user_mapping

Table créée automatiquement par la commande `create_user_mappings`:

```sql
CREATE TABLE user_mapping (
    id INT AUTO_INCREMENT PRIMARY KEY,
    flowr_user_id INT UNIQUE NOT NULL,
    flowr_username VARCHAR(150) NOT NULL,
    django_user_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (django_user_id) REFERENCES auth_user(id)
);
```

## Statistiques de mapping

Après avoir exécuté `create_user_mappings`, vous verrez:
- Nombre d'utilisateurs flowr trouvés
- Nombre d'utilisateurs Django trouvés
- Pourcentage de correspondances
- Nombre de jobs avec créateurs mappés

## Notes importantes

1. **Performance**: Les requêtes cross-database sont plus lentes, utilisez-les judicieusement
2. **Erreurs**: Toutes les requêtes cross-database sont encapsulées dans des try-catch
3. **Lecture seule**: Les données flowr sont en lecture seule depuis Django
4. **Managed=False**: Les modèles ne sont pas gérés par les migrations Django

## Dépendances

- Django 5.2+
- PyMySQL
- Connexion aux bases de données naboo_staging (port 5506) et flowr_db (port 5507)

## Commandes disponibles

```bash
# Créer les mappings utilisateurs
python manage.py create_user_mappings [--dry-run]

# Tester la connexion
python manage.py check

# Shell pour tester
python manage.py shell
```

## Exemple de test dans shell

```python
python manage.py shell

>>> from job_relations.models import JobRelation
>>> job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()
>>> job.flowr_job
{'id': 123, 'creator': 45, 'status': 'active', 'state': 1, 'name': 'Test Job', ...}
>>> job.get_django_owner_info()
{'id': 10, 'username': 'jdoe', 'first_name': 'John', 'last_name': 'Doe', ...}
```

