# Dossier data - Imports SQL

## 📍 Emplacement des fichiers d'import

Placez vos fichiers SQL d'export flowr **dans ce dossier** :

```
user_mapping/data/
├── users.sql      ← Placez ici
├── job_1.sql      ← Placez ici
└── README.md      (ce fichier)
```

## 📝 Format attendu

### users.sql
Export des utilisateurs depuis flowr :
```sql
INSERT INTO users VALUES (1, 'john.doe', 'john.doe@example.com', ...);
INSERT INTO users VALUES (2, 'jane.smith', 'jane.smith@example.com', ...);
```

### job_1.sql
Export des jobs depuis flowr :
```sql
INSERT INTO job_1 VALUES (101, 'data1', 'data2', 1, ...);  -- 1 = creator_id
INSERT INTO job_1 VALUES (102, 'data1', 'data2', 2, ...);  -- 2 = creator_id
```

## 🚀 Utilisation

Une fois les fichiers placés ici, exécutez :

```bash
# Depuis la racine du projet
cd /Users/JMSA/PycharmProjects/PythonProject/naboo

# Créer les mappings
python manage.py create_user_mappings --sql-file user_mapping/data/users.sql

# Mettre à jour les Jobs
python manage.py update_jobs_mappings --sql-file user_mapping/data/job_1.sql
```

## 🔒 Sécurité

Les fichiers `*.sql` dans ce dossier sont **ignorés par Git** (.gitignore) car ils peuvent contenir des données sensibles.

## 📚 Exemples

Consultez les fichiers d'exemple dans le dossier parent :
- `../users.sql.example`
- `../job_1.sql.example`

---

**Note** : Ce dossier est destiné aux fichiers d'import temporaires uniquement. Une fois le mapping effectué, vous pouvez supprimer ou archiver ces fichiers.



