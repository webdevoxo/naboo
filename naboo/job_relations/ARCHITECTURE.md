# Architecture du système Cross-Database

Diagrammes et explications de l'architecture du système de relations cross-database.

## 🏗️ Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────┐
│                        Django Project (Naboo)                    │
│                                                                  │
│  ┌────────────────────┐              ┌─────────────────────┐   │
│  │  job_relations     │              │  reporting          │   │
│  │  (nouvelle app)    │              │  (app existante)    │   │
│  │                    │              │                     │   │
│  │  - JobRelation     │◄─────────────┤  - Jobs (extended)  │   │
│  │  - FlowrJob        │              │  - Joblogs          │   │
│  │  - Managers        │              │  - Clients          │   │
│  └────────────────────┘              └─────────────────────┘   │
│           │                                    │                │
│           │                                    │                │
└───────────┼────────────────────────────────────┼────────────────┘
            │                                    │
            ▼                                    ▼
   ┌─────────────────┐              ┌──────────────────────┐
   │   flowr_db      │              │  naboo_staging       │
   │  (port 5507)    │              │  (port 5506)         │
   │                 │              │                      │
   │  Tables:        │              │  Tables:             │
   │  - job          │              │  - Jobs              │
   │  - users        │              │  - JobLogs           │
   │  - project      │              │  - Clients           │
   │  - task         │              │  - Depts             │
   │  - ...          │              │  - auth_user         │
   │                 │              │  - user_mapping ✨   │
   └─────────────────┘              └──────────────────────┘
         (Read-Only)                     (Read-Write)
```

## 🔄 Flux de données

### 1. Accès aux données Flowr depuis Django

```
User Request
    │
    ▼
Django View/Shell
    │
    ▼
JobRelation.objects.get(id=123)
    │
    ▼
job.flowr_job (property)
    │
    ▼
JobRelationManager.get_flowr_job()
    │
    ▼
connections['flowr_db'].cursor()
    │
    ▼
SQL Query → flowr_db.job table
    │
    ▼
Return dict with flowr data
    │
    ▼
Display to user
```

### 2. Mapping utilisateurs

```
Flowr User (flowr_db.users)
    │
    │ flowr_user_id, username
    ▼
user_mapping table
    │ django_user_id
    ▼
Django User (auth_user)
```

## 📊 Modèles de données

### JobRelation (naboo_staging.Jobs)

```python
JobRelation
├── Fields (Django ORM)
│   ├── id (AutoField)
│   ├── CLIENT (TextField)
│   ├── PROJECT (TextField)
│   ├── NUMBER (CharField)
│   ├── TITLE (TextField)
│   ├── active (BooleanField)
│   ├── flowr_job_id (IntegerField) ← Clé de liaison
│   └── flowr_user_id (IntegerField) ← Créateur flowr
│
├── Properties (Cross-DB)
│   ├── flowr_job → dict
│   └── is_flowr_active → bool
│
└── Methods (Cross-DB)
    ├── get_flowr_creator_info() → dict
    └── get_django_owner_info() → dict
```

### FlowrJob (flowr_db.job)

```python
FlowrJob (Read-Only)
├── Fields
│   ├── id (IntegerField)
│   ├── creator (IntegerField)
│   ├── status (CharField)
│   ├── state (BooleanField)
│   ├── name (CharField)
│   ├── job_number (CharField)
│   ├── created (DateField)
│   └── modified (DateTimeField)
│
└── Manager
    └── FlowrJobManager → routes to flowr_db
```

## 🗄️ Structure des bases de données

### naboo_staging (port 5506)

```
naboo_staging
├── Jobs ⭐ (lien via flowr_job_id)
│   ├── id
│   ├── CLIENT
│   ├── PROJECT
│   ├── NUMBER
│   ├── flowr_job_id ← Référence vers flowr_db.job.id
│   └── flowr_user_id ← Référence vers flowr_db.users.id
│
├── user_mapping ✨ (nouvelle table)
│   ├── id
│   ├── flowr_user_id ← Référence vers flowr_db.users.id
│   ├── flowr_username
│   ├── django_user_id ← FK vers auth_user.id
│   ├── created_at
│   └── updated_at
│
├── auth_user (Django)
│   ├── id
│   ├── username
│   ├── email
│   └── ...
│
└── ... (autres tables Django)
```

### flowr_db (port 5507)

```
flowr_db (Read-Only from Django)
├── job ⭐
│   ├── id ← Référencé par Jobs.flowr_job_id
│   ├── creator ← ID dans users table
│   ├── status
│   ├── state
│   ├── name
│   ├── job_number
│   ├── created
│   └── modified
│
├── users ⭐
│   ├── id ← Référencé par Jobs.flowr_user_id
│   ├── username ← Mappé avec auth_user.username
│   └── client_id
│
└── ... (autres tables flowr)
```

## 🔗 Relations entre les tables

```
naboo_staging.Jobs.flowr_job_id ──┐
                                   │
                                   ├──► flowr_db.job.id
                                   │
naboo_staging.Jobs.flowr_user_id ─┤
                                   │
                                   ├──► flowr_db.users.id
                                   │
                                   │
flowr_db.users.id ────────────────┤
                                   │
                                   ├──► user_mapping.flowr_user_id
                                   │
user_mapping.django_user_id ──────┤
                                   │
                                   └──► auth_user.id
```

## 🎭 Managers et routing

### JobRelationManager

```python
class JobRelationManager(models.Manager):
    def get_flowr_job(self, flowr_job_id):
        # Route vers flowr_db
        with connections['flowr_db'].cursor() as cursor:
            cursor.execute("SELECT ... FROM job WHERE id = %s")
            return dict(...)
```

### FlowrJobManager

```python
class FlowrJobManager(models.Manager):
    def get_queryset(self):
        # Route automatiquement vers flowr_db
        return super().get_queryset().using('flowr_db')
```

## 📡 Interface Admin

```
Admin Interface (/admin/job_relations/)
    │
    ├─► JobRelationAdmin
    │   ├── list_display
    │   │   ├── id, CLIENT, PROJECT, NUMBER
    │   │   ├── flowr_status() ← Real-time query to flowr_db
    │   │   └── owner() ← Via user_mapping
    │   │
    │   └── fieldsets
    │       ├── Job Information
    │       ├── Flowr Mapping
    │       ├── Job Details
    │       └── Timestamps
    │
    └─► FlowrJobAdmin (Read-Only)
        └── list_display
            └── id, job_number, name, status, state
```

## 🔐 Sécurité et permissions

### Accès aux bases de données

```
Django Settings
├── DATABASES['default']
│   ├── User: naboo_staging
│   ├── Password: naboo_staging
│   └── Permissions: FULL (Read/Write)
│
└── DATABASES['flowr_db']
    ├── User: flowr_db
    ├── Password: flowr_db
    └── Permissions: READ-ONLY (from Django)
```

### Modèles

- **managed = False** → Django ne crée/modifie pas les tables
- **Lecture seule** → Pas de .save(), .delete() sur FlowrJob
- **Validation** → Toutes les requêtes sont dans try/catch

## 📈 Performance

### Optimisations

1. **Requêtes minimales**
   - Les propriétés cross-db sont appelées uniquement si nécessaire
   - Pas de lazy loading sur l'admin list_display

2. **Cache potentiel**
   ```python
   from django.core.cache import cache
   
   cache_key = f'flowr_job_{flowr_job_id}'
   data = cache.get(cache_key)
   if not data:
       data = get_from_flowr_db()
       cache.set(cache_key, data, 3600)
   ```

3. **Bulk queries**
   ```python
   # Une seule requête pour plusieurs jobs
   with connections['flowr_db'].cursor() as cursor:
       cursor.execute("""
           SELECT * FROM job 
           WHERE id IN (%s, %s, %s)
       """, [id1, id2, id3])
   ```

## 🧪 Tests

### Command: test_cross_database

```
python manage.py test_cross_database
    │
    ├─► Test 1: Database Connections
    │   ├── Check naboo_staging
    │   └── Check flowr_db
    │
    ├─► Test 2: Table Existence
    │   ├── naboo_staging.Jobs
    │   ├── flowr_db.job
    │   ├── flowr_db.users
    │   └── naboo_staging.user_mapping
    │
    ├─► Test 3: Model Access
    │   ├── JobRelation.objects.count()
    │   └── FlowrJob.objects.using('flowr_db').count()
    │
    ├─► Test 4: Cross-Database Queries
    │   ├── job.flowr_job
    │   ├── job.is_flowr_active
    │   ├── job.get_flowr_creator_info()
    │   └── job.get_django_owner_info()
    │
    └─► Test 5: Statistics
        ├── Total jobs
        ├── Jobs with flowr_job_id
        ├── Jobs with flowr_user_id
        └── Jobs with mapped owners
```

## 🔄 Flux de création des mappings

```
python manage.py create_user_mappings
    │
    ├─► Fetch flowr_db.users
    │   └── SELECT id, username FROM users
    │
    ├─► Fetch auth_user
    │   └── SELECT id, username FROM auth_user
    │
    ├─► Match usernames (case-insensitive)
    │   └── flowr_username.lower() == django_username.lower()
    │
    ├─► Create user_mapping table
    │   └── CREATE TABLE IF NOT EXISTS user_mapping (...)
    │
    ├─► Insert/Update mappings
    │   └── INSERT INTO user_mapping (...) ON DUPLICATE KEY UPDATE
    │
    └─► Display statistics
        ├── Total flowr users
        ├── Total Django users
        ├── Matches found
        └── Jobs with mapped creators
```

## 🎯 Points clés de l'architecture

1. **Séparation des préoccupations**
   - App `job_relations` gère uniquement le cross-database
   - App `reporting` reste inchangée (sauf méthodes helper)

2. **Lecture seule sur flowr_db**
   - Aucune modification des données flowr depuis Django
   - `managed = False` sur tous les modèles flowr

3. **Mapping flexible**
   - user_mapping permet de lier flowr ↔ Django
   - Extensible pour d'autres types de mappings

4. **Robustesse**
   - Toutes les requêtes cross-db dans try/catch
   - Tests automatisés via management command

5. **Documentation**
   - Chaque niveau d'expertise a son guide
   - Exemples nombreux et variés

---

**Version:** 1.0  
**Date:** Octobre 2025  
**Status:** ✅ Production Ready

