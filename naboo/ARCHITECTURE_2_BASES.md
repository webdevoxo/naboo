# Architecture Dual-Database NABOO

## 📊 Vue d'ensemble

Le projet NABOO utilise **2 bases de données MySQL** distinctes avec des connexions cross-database :

### Base de données 1 : `naboo_staging` (DEFAULT)
- **Port** : 5506
- **Rôle** : Base principale Django pour la gestion des temps et des jobs locaux
- **Tables principales** :
  - `JobLogs` : Sauvegarde des temps
  - `Jobs` : Jobs avec extensions pour mapping flowr
  - `Clients` : Clients actifs
  - `Depts` : Départements
  - `DeptUsers` : Relations utilisateurs/départements
  - `CostCats` : Catégories de coûts
  - `user_mapping` : Mapping Django Users ↔ Flowr Users

### Base de données 2 : `flowr_db` (FLOWR_DB)
- **Port** : 5507
- **Rôle** : Base de données Flowr (système externe) en lecture seule
- **Tables principales** :
  - `job` : Jobs Flowr avec créateur et état
  - `users` : Utilisateurs Flowr
  - `client` : Clients Flowr
  - `project` : Projets Flowr

---

## 🔗 Modèles de connexion

### 1. UserMapping (naboo_staging)
**Fichier** : `user_mapping/models.py`

```python
class UserMapping(models.Model):
    user = models.OneToOneField(User)           # Django User
    flowr_user_id = models.IntegerField()       # ID dans flowr_db.users
    flowr_username = models.CharField()         # Username dans flowr
```

**Utilité** : Mapper un utilisateur Django avec son compte Flowr

**Table** : `naboo_staging.user_mapping`

---

### 2. Jobs (naboo_staging) - Extended
**Fichier** : `reporting/models.py`

```python
class Jobs(models.Model):
    # Champs locaux classiques
    client = models.TextField()
    project = models.TextField()
    number = models.CharField()
    title = models.TextField()
    active = models.BooleanField()          # 0 ou 1 en MySQL
    
    # Champs de mapping avec flowr_db
    flowr_job_id = models.IntegerField()    # ID du job dans flowr_db.job
    flowr_user_id = models.IntegerField()   # Creator du job (flowr_db.users.id)
```

**Table** : `naboo_staging.Jobs`

---

### 3. FlowrJob (flowr_db) - Read Only
**Fichier** : `job_relations/models.py`

```python
class FlowrJob(models.Model):
    id = models.IntegerField(primary_key=True)
    creator = models.IntegerField()         # ID du créateur (flowr_db.users.id)
    state = models.BooleanField()           # 0=inactif, 1=actif
    name = models.CharField()
    job_number = models.CharField()
    
    class Meta:
        db_table = 'job'
        using = 'flowr_db'                  # Connexion explicite
```

**Table** : `flowr_db.job`

---

### 4. JobRelation (naboo_staging) - Hybrid Model
**Fichier** : `job_relations/models.py`

```python
class JobRelation(models.Model):
    # Même table que Jobs mais avec méthodes cross-database
    flowr_job_id = models.IntegerField()
    flowr_user_id = models.IntegerField()
    
    @property
    def flowr_job(self):
        # Va chercher les données dans flowr_db.job
        return get_flowr_job(self.flowr_job_id)
    
    def get_flowr_creator_info(self):
        # Va chercher les données dans flowr_db.users
        
    def get_django_owner_info(self):
        # Via user_mapping, récupère le Django User correspondant
```

**Table** : `naboo_staging.Jobs` (même table que Jobs)

---

## 🔄 Flux de données : Récupérer "Mes Jobs"

### Objectif
Un utilisateur Django connecté veut voir ses jobs dont il est propriétaire (owner) dans Flowr.

### Étape 1 : Identifier l'utilisateur Django
```python
request.user  # Utilisateur Django connecté
```

### Étape 2 : Trouver son flowr_user_id
```python
user_mapping = UserMapping.objects.get(user=request.user)
flowr_user_id = user_mapping.flowr_user_id
```
**SQL** :
```sql
SELECT flowr_user_id 
FROM naboo_staging.user_mapping 
WHERE user_id = <django_user_id>
```

### Étape 3 : Récupérer les jobs locaux liés
```python
my_jobs = Jobs.objects.filter(
    flowr_user_id=flowr_user_id,
    active=1
).order_by('client', 'number')
```
**SQL** :
```sql
SELECT * 
FROM naboo_staging.Jobs 
WHERE flowr_user_id = <flowr_user_id> 
  AND active = 1
ORDER BY client, number
```

### Étape 4 (Optionnel) : Enrichir avec données Flowr
Pour chaque job, on peut aller chercher les infos détaillées dans flowr_db :

```python
job_relation = JobRelation.objects.get(id=job.id)
flowr_data = job_relation.flowr_job  # Requête cross-database
```

**SQL Cross-Database** :
```sql
SELECT id, creator, state, name, job_number
FROM flowr_db.job
WHERE id = <flowr_job_id>
```

---

## 📋 Schéma de relation

```
┌─────────────────────────────────────────────────────────────┐
│                    NABOO_STAGING (default)                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐         ┌──────────────────┐             │
│  │ auth_user    │         │  user_mapping    │             │
│  ├──────────────┤         ├──────────────────┤             │
│  │ id (PK)      │◄────────┤ user_id (FK)     │             │
│  │ username     │         │ flowr_user_id ───┼─────┐       │
│  └──────────────┘         │ flowr_username   │     │       │
│                           └──────────────────┘     │       │
│                                                     │       │
│  ┌──────────────────────────────────────────┐      │       │
│  │              Jobs                        │      │       │
│  ├──────────────────────────────────────────┤      │       │
│  │ id (PK)                                  │      │       │
│  │ client, project, number, title           │      │       │
│  │ active (BooleanField = 0/1)              │      │       │
│  │ flowr_job_id    ─────────────────────────┼──────┼───┐   │
│  │ flowr_user_id   ◄────────────────────────┘      │   │   │
│  └──────────────────────────────────────────┘      │   │   │
│                                                     │   │   │
└─────────────────────────────────────────────────────┼───┼───┘
                                                      │   │
                                                      │   │
┌─────────────────────────────────────────────────────┼───┼───┐
│                    FLOWR_DB (flowr_db)              │   │   │
├─────────────────────────────────────────────────────┼───┼───┤
│                                                     │   │   │
│  ┌──────────────────────────┐                      │   │   │
│  │        users             │                      │   │   │
│  ├──────────────────────────┤                      │   │   │
│  │ id (PK)      ◄───────────┼──────────────────────┘   │   │
│  │ username                 │                          │   │
│  │ client_id                │                          │   │
│  └──────────────────────────┘                          │   │
│            ▲                                            │   │
│            │                                            │   │
│  ┌─────────┴────────────────┐                          │   │
│  │        job               │                          │   │
│  ├──────────────────────────┤                          │   │
│  │ id (PK)      ◄───────────┼──────────────────────────┘   │
│  │ creator (FK → users.id)  │                              │
│  │ state (0/1)              │                              │
│  │ name                     │                              │
│  │ job_number               │                              │
│  └──────────────────────────┘                              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Cas d'usage : Vue bulk_timesheet_entry

### Code actuel
```python
from user_mapping.models import UserMapping
from reporting.models import Jobs

@login_required
def bulk_timesheet_entry(request):
    # Étape 1 : Identifier l'utilisateur Django
    user = request.user
    
    # Étape 2 : Trouver son flowr_user_id
    try:
        user_mapping = UserMapping.objects.get(user=user)
        flowr_user_id = user_mapping.flowr_user_id
        
        # Étape 3 : Récupérer ses jobs (owner)
        my_jobs = Jobs.objects.filter(
            flowr_user_id=flowr_user_id,
            active=1  # Filtrer uniquement les jobs actifs
        ).order_by('client', 'number')
        
    except UserMapping.DoesNotExist:
        my_jobs = []
        flowr_user_id = None
    
    context = {
        'my_jobs': my_jobs,
        'flowr_user_id': flowr_user_id,
    }
    
    return render(request, 'logsaver/bulk_entry.html', context)
```

### Template affichage
```html
{% if my_jobs %}
    {% for job in my_jobs %}
        <tr>
            <td>{{ job.client }}</td>
            <td>{{ job.project }}</td>
            <td>{{ job.number }}</td>
            <td>{{ job.title }}</td>
        </tr>
    {% endfor %}
{% else %}
    {% if flowr_user_id %}
        Aucun job actif pour flowr_user_id: {{ flowr_user_id }}
    {% else %}
        Utilisateur non mappé
    {% endif %}
{% endif %}
```

---

## ⚠️ Points d'attention

### 1. Champ `active` dans MySQL
```python
# Django définit comme BooleanField
active = models.BooleanField(default=True)

# Mais MySQL stocke comme TINYINT(1) : 0 ou 1
# Il faut donc filtrer avec :
Jobs.objects.filter(active=1)  # ✅ CORRECT
# Et non :
Jobs.objects.filter(active=True)  # ❌ Peut ne pas fonctionner
```

### 2. État du job dans flowr_db
Le job peut avoir 2 états :
- **naboo_staging.Jobs.active** : 0/1 (job actif dans naboo)
- **flowr_db.job.state** : 0/1 (job actif dans flowr)

Pour être sûr qu'un job est vraiment actif, il faut vérifier les 2 :
```python
from job_relations.models import JobRelation

job_relation = JobRelation.objects.get(id=job_id)
is_fully_active = job_relation.active == 1 and job_relation.is_flowr_active
```

### 3. Connexions multiples
- **Django ORM par défaut** : utilise `naboo_staging`
- **Pour flowr_db** : utiliser `.using('flowr_db')` ou `JobRelationManager`

```python
# Requête sur naboo_staging (default)
Jobs.objects.all()

# Requête sur flowr_db
FlowrJob.objects.all()  # Automatique via FlowrJobManager
```

### 4. UserMapping obligatoire
Si un utilisateur Django n'a pas de `UserMapping` :
- Il ne peut pas voir "ses jobs"
- Prévoir un message clair
- Rediriger vers l'admin pour créer le mapping

---

## 🔧 Commandes utiles

### Vérifier les mappings utilisateurs
```bash
python manage.py shell
```
```python
from user_mapping.models import UserMapping

# Lister tous les mappings
for mapping in UserMapping.objects.all():
    print(f"{mapping.user.username} → flowr:{mapping.flowr_user_id}")

# Vérifier un utilisateur spécifique
user = User.objects.get(username='mon_username')
try:
    mapping = UserMapping.objects.get(user=user)
    print(f"flowr_user_id: {mapping.flowr_user_id}")
except UserMapping.DoesNotExist:
    print("Pas de mapping pour cet utilisateur")
```

### Vérifier les jobs d'un utilisateur
```python
from reporting.models import Jobs

flowr_user_id = 123  # Remplacer par le vrai ID

jobs = Jobs.objects.filter(
    flowr_user_id=flowr_user_id,
    active=1
)

for job in jobs:
    print(f"{job.number} - {job.client} - {job.title}")
```

### Tester une requête cross-database
```python
from job_relations.models import JobRelation

# Job local
job = Jobs.objects.get(id=1)

# Relation cross-database
job_relation = JobRelation.objects.get(id=job.id)

# Récupérer les infos flowr
flowr_data = job_relation.flowr_job
print(flowr_data)

# Récupérer le créateur
creator_info = job_relation.get_flowr_creator_info()
print(creator_info)

# Récupérer l'owner Django
django_owner = job_relation.get_django_owner_info()
print(django_owner)
```

---

## 📚 Fichiers clés

| Fichier | Rôle |
|---------|------|
| `naboo/settings.py` | Configuration des 2 bases de données |
| `user_mapping/models.py` | Modèle UserMapping (Django ↔ Flowr) |
| `reporting/models.py` | Modèle Jobs avec champs flowr_* |
| `job_relations/models.py` | FlowrJob et JobRelation (cross-database) |
| `compilation/flowr_pack_models/Job.py` | Modèle Job de flowr_db (lecture seule) |
| `compilation/flowr_pack_models/Users.py` | Modèle Users de flowr_db (lecture seule) |

---

## ✅ Résumé

**Problématique** : Un utilisateur Django veut voir ses jobs dont il est propriétaire dans Flowr

**Solution** :
1. **UserMapping** : relie Django User → flowr_user_id
2. **Jobs.flowr_user_id** : identifie le propriétaire du job
3. **Filtrage** : `Jobs.objects.filter(flowr_user_id=X, active=1)`
4. **Affichage** : Liste des jobs dans le template

**Connexions** :
- `naboo_staging` (port 5506) : Jobs, UserMapping, Django auth
- `flowr_db` (port 5507) : job, users (lecture seule)

**Attention** :
- Toujours utiliser `active=1` (pas `active=True`)
- Gérer le cas `UserMapping.DoesNotExist`
- Vérifier les 2 états : naboo.active ET flowr.state

