# Architecture User Mapping

## 📐 Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────────┐
│                         PROJET NABOO                             │
│                                                                   │
│  ┌──────────────┐         ┌──────────────┐                      │
│  │ Django User  │◄───1:1──┤ UserMapping  │                      │
│  │              │         │              │                      │
│  │ - username   │         │ - flowr_user_id                     │
│  │ - email      │         │ - flowr_username                    │
│  │ - ...        │         │ - created_at                        │
│  └──────────────┘         │ - updated_at │                      │
│                           └──────────────┘                       │
│                                 │                                │
│                                 │ Utilise pour                   │
│                                 ▼                                │
│                           ┌──────────────┐                       │
│                           │    Jobs      │                       │
│                           │              │                       │
│                           │ - id         │                       │
│                           │ - number     │                       │
│                           │ - title      │                       │
│                           │ - flowr_job_id   ◄── AJOUTÉ         │
│                           │ - flowr_user_id  ◄── AJOUTÉ         │
│                           └──────────────┘                       │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘

         ▲                              ▲
         │                              │
         │ Alimenté par                 │ Alimenté par
         │                              │
    ┌────┴─────┐                   ┌────┴─────┐
    │users.sql │                   │job_1.sql │
    │          │                   │          │
    │ id, user │                   │ id, creator
    └──────────┘                   └──────────┘
```

## 🔄 Flux de données

### 1. Création des mappings utilisateurs

```
users.sql
   │
   │ (1) Parse avec regex
   ▼
┌─────────────────────┐
│ create_user_mappings│
└─────────────────────┘
   │
   │ (2) Match usernames
   ▼
Django User ◄──1:1──► UserMapping
   │                      │
   │                      ├─ flowr_user_id
   │                      └─ flowr_username
   │
   ▼
Base de données
```

### 2. Mise à jour des Jobs

```
job_1.sql
   │
   │ (1) Parse avec regex
   ▼
┌──────────────────────┐
│ update_jobs_mappings │
└──────────────────────┘
   │
   │ (2) Cherche UserMapping par flowr_user_id
   ▼
UserMapping
   │
   │ (3) Récupère flowr_user_id
   ▼
UPDATE Jobs SET
   flowr_job_id = job_1.id
   flowr_user_id = UserMapping.flowr_user_id
   │
   ▼
Base de données
```

## 🗄️ Schéma de base de données

### Table : user_mapping

```sql
CREATE TABLE user_mapping (
    id              BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id         INT NOT NULL UNIQUE,          -- FK vers auth_user
    flowr_user_id   INT NOT NULL,                 -- ID flowr
    flowr_username  VARCHAR(255) NOT NULL,        -- Username flowr
    created_at      DATETIME NOT NULL,
    updated_at      DATETIME NOT NULL,
    
    FOREIGN KEY (user_id) REFERENCES auth_user(id) ON DELETE CASCADE,
    INDEX idx_flowr_user_id (flowr_user_id)
);
```

### Table : Jobs (modifications)

```sql
ALTER TABLE Jobs ADD COLUMN flowr_job_id INT NULL;
ALTER TABLE Jobs ADD COLUMN flowr_user_id INT NULL;

CREATE INDEX idx_jobs_flowr_job_id ON Jobs(flowr_job_id);
CREATE INDEX idx_jobs_flowr_user_id ON Jobs(flowr_user_id);
```

## 🧩 Composants

### Modèles Django

```python
UserMapping
├── user: OneToOneField(User)
├── flowr_user_id: IntegerField
├── flowr_username: CharField(255)
├── created_at: DateTimeField(auto_now_add=True)
└── updated_at: DateTimeField(auto_now=True)

Jobs (étendu)
├── ... champs existants ...
├── flowr_job_id: IntegerField(null=True)
└── flowr_user_id: IntegerField(null=True)
```

### Commandes de management

```
create_user_mappings
├── Input: users.sql
├── Parse: regex r'\((\d+),\s*\'([^\']+)\','
├── Match: username (case-insensitive)
└── Output: UserMapping records

update_jobs_mappings
├── Input: job_1.sql
├── Parse: regex r'\((\d+),\s*[^,]*,\s*[^,]*,\s*(\d+),'
├── Lookup: UserMapping by flowr_user_id
└── Output: UPDATE Jobs SET flowr_job_id, flowr_user_id

revert_user_mapping
└── DELETE FROM user_mapping

revert_jobs_mapping
└── UPDATE Jobs SET flowr_job_id=NULL, flowr_user_id=NULL
```

### Admin Django

```
CustomUserAdmin
└── Extends BaseUserAdmin
    ├── Inline: UserMappingInline
    └── List display: + flowr_user_id column

UserMappingAdmin
├── List display: django_username, flowr_user_id, flowr_username
├── Search: username, flowr_username, flowr_user_id
└── Filters: created_at, updated_at
```

## 🔐 Sécurité et intégrité

### Contraintes

1. **OneToOne** : Un User ↔ Un UserMapping (pas de duplications)
2. **Transactions** : Toutes les opérations en masse utilisent des transactions
3. **Validation** : Vérification de l'existence des colonnes avant UPDATE
4. **Cascade** : Si User supprimé → UserMapping supprimé automatiquement

### Réversibilité

```
┌──────────────────┐     ┌──────────────────┐
│ create_user      │ ◄──►│ revert_user      │
│ _mappings        │     │ _mapping         │
└──────────────────┘     └──────────────────┘

┌──────────────────┐     ┌──────────────────┐
│ update_jobs      │ ◄──►│ revert_jobs      │
│ _mappings        │     │ _mapping         │
└──────────────────┘     └──────────────────┘

┌──────────────────┐     ┌──────────────────┐
│ add_flowr_fields │ ◄──►│ revert_flowr     │
│ _to_jobs.sql     │     │ _fields_from     │
│                  │     │ _jobs.sql        │
└──────────────────┘     └──────────────────┘
```

## 📊 Patterns utilisés

### 1. Strategy Pattern
Les commandes de management encapsulent différentes stratégies :
- Parse SQL
- Match usernames
- Update par batch

### 2. Repository Pattern
Les modèles Django agissent comme repositories :
- UserMapping.objects.filter(...)
- User.flowr_mapping (relation inverse)

### 3. Command Pattern
Les management commands suivent le pattern Command :
- Encapsulation de l'opération
- Support de --dry-run (preview)
- Réversibilité (undo)

### 4. Batch Processing
Pour les grandes quantités de données :
- Traitement par lots (default: 100)
- Transactions par batch
- Commit progressif

## 🔍 Dépendances

```
user_mapping/
├── Django Core
│   ├── models
│   ├── admin
│   └── management.commands
├── Django Auth
│   └── User model
├── reporting
│   └── Jobs model
└── Python stdlib
    ├── re (regex)
    └── os (file operations)
```

## 🎯 Cas d'usage

### Cas 1 : Mapping initial
```
1. Exporter users depuis flowr → users.sql
2. create_user_mappings --dry-run
3. create_user_mappings
4. Vérifier dans admin
```

### Cas 2 : Enrichissement des Jobs
```
1. Exporter jobs depuis flowr → job_1.sql
2. update_jobs_mappings --dry-run
3. update_jobs_mappings --batch-size=200
4. Vérifier les Jobs dans la DB
```

### Cas 3 : Réinitialisation complète
```
1. revert_jobs_mapping --no-confirm
2. revert_user_mapping --no-confirm
3. (Optionnel) Exécuter revert_flowr_fields_from_jobs.sql
```

### Cas 4 : Mise à jour incrémentale
```
1. Nouveau users.sql avec utilisateurs supplémentaires
2. create_user_mappings (ignore les doublons)
3. update_jobs_mappings (met à jour les nouveaux jobs)
```

## ⚡ Performance

### Optimisations

1. **Index** : Sur flowr_user_id et flowr_job_id
2. **Batch processing** : Traitement par lots configurables
3. **Transactions** : Commit par batch au lieu de commit individuel
4. **Regex compilés** : Les patterns regex sont compilés une seule fois

### Complexité

```
create_user_mappings:
- Parse SQL:    O(n) où n = nombre d'utilisateurs dans users.sql
- Match:        O(n) avec index sur username
- Insert:       O(n) bulk insert

update_jobs_mappings:
- Parse SQL:    O(m) où m = nombre de jobs dans job_1.sql
- Lookup:       O(1) avec index sur flowr_user_id
- Update:       O(m/batch_size) transactions
```

## 🧪 Tests

```
UserMappingModelTest
├── test_create_user_mapping          ✓
├── test_user_mapping_str              ✓
├── test_one_to_one_relationship       ✓
├── test_multiple_mappings             ✓
└── test_user_without_mapping          ✓

UserMappingManagementCommandsTest
├── test_create_user_mappings_dry_run  TODO
└── test_revert_user_mapping_dry_run   TODO
```

## 📈 Extensibilité

### Points d'extension possibles

1. **Nouveaux champs** : Ajouter d'autres champs flowr dans UserMapping
2. **Autres tables** : Mapper d'autres tables (Projects, Tasks, etc.)
3. **Export** : Commande pour exporter les mappings vers CSV
4. **Sync** : Synchronisation bidirectionnelle Django ↔ flowr
5. **API REST** : Exposer les mappings via API

### Interface REST (exemple)

```python
# Futur : API pour interroger les mappings
GET /api/user-mappings/
GET /api/user-mappings/{user_id}/
GET /api/jobs/{job_id}/creator/
```

---

**Architecture conçue pour** : Scalabilité, Réversibilité, Maintenabilité  
**Version** : 1.0  
**Date** : Octobre 2025



