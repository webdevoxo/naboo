# ✅ Configuration Cross-Database Terminée

Le système de relations cross-database entre `naboo_staging` et `flowr_db` a été configuré avec succès!

## 📦 Ce qui a été installé

### 1. Configuration des bases de données
- ✅ Base `naboo_staging` configurée (port 5506)
- ✅ Base `flowr_db` configurée (port 5507)
- ✅ Configuration dans `naboo/settings.py`

### 2. Application Django `job_relations`
- ✅ App créée dans `/job_relations/`
- ✅ Modèles `FlowrJob` et `JobRelation`
- ✅ Managers custom pour accès cross-database
- ✅ Interface Admin configurée
- ✅ Ajoutée aux `INSTALLED_APPS`

### 3. Commandes de management
- ✅ `create_user_mappings` - Créer les mappings utilisateurs
- ✅ `test_cross_database` - Tester le système

### 4. Modèles améliorés
- ✅ Méthodes cross-database ajoutées au modèle `Jobs` existant dans `reporting/models.py`

## 📂 Fichiers créés

```
job_relations/
├── __init__.py
├── apps.py
├── models.py              # FlowrJob, JobRelation avec managers
├── admin.py               # Interface admin
├── views.py
├── tests.py
├── README.md              # Documentation complète
├── INSTALLATION.md        # Guide d'installation détaillé
├── QUICKSTART.md          # Guide de démarrage rapide
├── migrations/
│   ├── __init__.py
│   └── 0001_initial.py
└── management/
    └── commands/
        ├── __init__.py
        ├── create_user_mappings.py
        └── test_cross_database.py
```

## 🚀 Prochaines étapes

### Étape 1: Démarrer Docker (si pas déjà fait)

```bash
cd /Users/JMSA/PycharmProjects/PythonProject/naboo
docker-compose up -d
```

### Étape 2: Importer la base flowr_db

Le fichier `flowr_prod.sql.gz` devrait être sur votre Desktop.

```bash
# Import direct
gunzip -c ~/Desktop/flowr_prod.sql.gz | docker exec -i naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db
```

### Étape 3: Tester la configuration

```bash
python manage.py test_cross_database
```

Cette commande va vérifier:
- ✅ Connexion aux deux bases de données
- ✅ Existence des tables
- ✅ Accès via les modèles Django
- ✅ Requêtes cross-database
- ✅ Statistiques de mapping

### Étape 4: Créer les mappings utilisateurs

```bash
# Dry-run pour voir ce qui serait créé
python manage.py create_user_mappings --dry-run

# Créer les mappings
python manage.py create_user_mappings
```

Résultat attendu:
- ~741 utilisateurs dans flowr_db
- ~798 utilisateurs dans Django
- ~236 correspondances (31.8%)
- Table `user_mapping` créée automatiquement

### Étape 5: Tester l'accès

#### Via le shell Django:

```bash
python manage.py shell
```

```python
from job_relations.models import JobRelation

# Récupérer un job avec mapping
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()

# Afficher les infos
print(f"Job: {job.NUMBER} - {job.CLIENT}")
print(f"Flowr data: {job.flowr_job}")
print(f"Active: {job.is_flowr_active}")
print(f"Owner: {job.get_django_owner_info()}")
```

#### Via l'interface Admin:

```bash
python manage.py runserver
```

Ouvrir: `http://localhost:8000/admin/job_relations/`

## 📊 Fonctionnalités disponibles

### Modèle JobRelation

```python
from job_relations.models import JobRelation

job = JobRelation.objects.get(id=123)

# Propriétés
job.flowr_job              # Dict avec données flowr
job.is_flowr_active        # Boolean

# Méthodes
job.get_flowr_creator_info()     # Info créateur flowr
job.get_django_owner_info()      # Info propriétaire Django
```

### Modèle Jobs (reporting)

```python
from reporting.models import Jobs

job = Jobs.objects.get(id=123)

# Nouvelles méthodes ajoutées
job.get_flowr_job_data()         # Dict avec données flowr
job.is_flowr_active              # Boolean (property)
job.get_flowr_creator_info()     # Info créateur
```

### Interface Admin

- Liste des jobs avec mapping flowr
- Colonne "Flowr Status" en temps réel
- Colonne "Owner" avec mapping Django
- Filtres par statut, billable, date
- Recherche par client, projet, numéro

## 📚 Documentation

### Guides disponibles

1. **Quick Start** - `job_relations/QUICKSTART.md`
   - Setup en 5 minutes
   - Commandes essentielles

2. **Installation** - `job_relations/INSTALLATION.md`
   - Guide pas à pas détaillé
   - Dépannage
   - Commandes Docker

3. **Documentation API** - `job_relations/README.md`
   - Utilisation des modèles
   - Exemples de code
   - Propriétés et méthodes

4. **Référence technique** - `/Users/JMSA/Downloads/naboo_fowr_job_cross_reference/CROSS_DATABASE_SETUP_PROMPT.md`
   - Spécifications complètes
   - Architecture du système

## 🔧 Commandes utiles

```bash
# Tester le système
python manage.py test_cross_database

# Créer/mettre à jour les mappings
python manage.py create_user_mappings [--dry-run]

# Vérifier la config Django
python manage.py check

# Accès direct à flowr_db
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db

# Voir les logs Docker
docker-compose logs -f flowr_db

# Redémarrer les conteneurs
docker-compose restart
```

## 🎯 Statistiques attendues

Après l'import et la création des mappings:

- **Total jobs**: ~60,000+
- **Jobs avec flowr_job_id**: ~47,000 (79%)
- **Utilisateurs flowr**: ~741
- **Utilisateurs Django**: ~798
- **Mappings username**: ~236 (31.8%)
- **Jobs avec propriétaire mappé**: ~41,000 (88%)

## ⚠️ Points importants

1. **Performances**: Les requêtes cross-database sont plus lentes
2. **Lecture seule**: Les données flowr sont en lecture seule
3. **Managed=False**: Les modèles ne créent pas de tables
4. **Erreurs**: Toutes les requêtes sont sécurisées avec try/catch

## 🐛 Dépannage

### Problème: Connexion refusée

```bash
docker ps  # Vérifier que les conteneurs sont actifs
docker-compose restart
```

### Problème: Table n'existe pas

```bash
# Vérifier dans flowr_db
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SHOW TABLES;"
```

### Problème: Import très lent

Ajoutez dans `docker-compose.yml` sous `flowr_db`:

```yaml
command: --innodb-buffer-pool-size=256M --max-allowed-packet=64M
```

## 📞 Support

Pour plus d'informations ou en cas de problème:

1. Consultez `job_relations/INSTALLATION.md` pour le dépannage
2. Lancez `python manage.py test_cross_database` pour diagnostiquer
3. Vérifiez les logs: `docker-compose logs -f flowr_db`

---

**Configuration effectuée le**: {{ date }}

**Version Django**: 5.2+

**Bases de données**:
- naboo_staging (localhost:5506)
- flowr_db (localhost:5507)

**Status**: ✅ Prêt à l'emploi (après import flowr_db)

