# Installation du système Cross-Database

Ce guide vous aidera à configurer le système de relations cross-database entre `naboo_staging` et `flowr_db`.

## Prérequis

1. **Docker et Docker Compose** installés
2. **Python 3.x** et environnement virtuel configuré
3. **Fichier flowr_prod.sql.gz** disponible sur le Desktop

## Étape 1: Configuration Docker

Vérifiez que votre `docker-compose.yml` contient bien les deux bases de données:

```yaml
services:
  db:
    image: mariadb:lts-noble
    volumes:
      - db_data:/var/lib/mysql:Z
    environment:
      - MARIADB_USER=naboo_staging
      - MARIADB_PASSWORD=naboo_staging
      - MARIADB_DATABASE=naboo_staging
      - MARIADB_ROOT_PASSWORD=naboo_staging
    ports:
      - "127.0.0.1:5506:3306"

  flowr_db:
    image: mariadb:lts-noble
    volumes:
      - flowr_db_data:/var/lib/mysql:Z
    environment:
      - MARIADB_USER=flowr_db
      - MARIADB_PASSWORD=flowr_db
      - MARIADB_DATABASE=flowr_db
      - MARIADB_ROOT_PASSWORD=flowr_db
    ports:
      - "127.0.0.1:5507:3306"

volumes:
  db_data:
  flowr_db_data:
```

## Étape 2: Démarrer les conteneurs Docker

```bash
cd /Users/JMSA/PycharmProjects/PythonProject/naboo
docker-compose up -d
```

Vérifiez que les conteneurs sont bien démarrés:

```bash
docker ps
```

Vous devriez voir `naboo-db-1` et `naboo-flowr_db-1` en cours d'exécution.

## Étape 3: Importer la base de données flowr_prod

### Option 1: Import direct (recommandé)

```bash
# Depuis le répertoire naboo
cd /Users/JMSA/PycharmProjects/PythonProject/naboo

# Importer depuis le Desktop
gunzip -c ~/Desktop/flowr_prod.sql.gz | docker exec -i naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db
```

### Option 2: Copier puis importer

```bash
# Copier le fichier dans le conteneur
docker cp ~/Desktop/flowr_prod.sql.gz naboo-flowr_db-1:/tmp/

# Se connecter au conteneur
docker exec -it naboo-flowr_db-1 bash

# Dans le conteneur
cd /tmp
gunzip flowr_prod.sql.gz
mariadb -u flowr_db -pflowr_db flowr_db < flowr_prod.sql
exit
```

### Vérification de l'import

```bash
# Vérifier les tables
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SHOW TABLES;"

# Compter les jobs
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SELECT COUNT(*) FROM job;"

# Compter les utilisateurs
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SELECT COUNT(*) FROM users;"
```

## Étape 4: Tester la connexion Django

```bash
# Activer l'environnement virtuel si nécessaire
# source venv/bin/activate

# Tester la configuration
python manage.py check

# Tester l'accès aux bases de données
python manage.py dbshell --database=default
# Tapez "exit;" pour sortir

python manage.py dbshell --database=flowr_db
# Tapez "exit;" pour sortir
```

## Étape 5: Créer les mappings utilisateurs

```bash
# Dry-run pour voir ce qui serait créé
python manage.py create_user_mappings --dry-run

# Créer réellement les mappings
python manage.py create_user_mappings
```

Vous devriez voir quelque chose comme:

```
✓ Found 741 users in flowr_db
✓ Found 798 users in Django
✓ Found 236 matching usernames (31.8%)
✓ Created: 236 new mappings
Job Statistics:
  Total jobs with flowr mapping: 47,097
  Jobs with mapped creators: 41,444 (88.0%)
  Jobs with unmapped creators: 5,653
```

## Étape 6: Tester le système cross-database

### Test 1: Via Django shell

```bash
python manage.py shell
```

```python
from job_relations.models import JobRelation

# Récupérer un job avec mapping flowr
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()

# Afficher les infos de base
print(f"Job Django: {job.NUMBER} - {job.CLIENT}")
print(f"Flowr Job ID: {job.flowr_job_id}")

# Accéder aux données flowr
flowr_data = job.flowr_job
if flowr_data:
    print(f"Nom flowr: {flowr_data['name']}")
    print(f"Statut flowr: {flowr_data['status']}")
    print(f"État flowr: {'Actif' if flowr_data['state'] else 'Inactif'}")

# Vérifier si actif
print(f"Job actif dans flowr: {job.is_flowr_active}")

# Créateur flowr
creator = job.get_flowr_creator_info()
if creator:
    print(f"Créateur flowr: {creator['username']} (ID: {creator['id']})")

# Propriétaire Django
owner = job.get_django_owner_info()
if owner:
    print(f"Propriétaire Django: {owner['username']} (ID: {owner['id']})")
else:
    print("Créateur non mappé à Django")
```

### Test 2: Via l'interface Admin

1. Démarrez le serveur: `python manage.py runserver`
2. Accédez à: `http://localhost:8000/admin/`
3. Naviguez vers `Job Relations` → `Job Relations`
4. Vous devriez voir:
   - Liste des jobs avec leur mapping flowr
   - Colonne "Flowr Status" montrant l'état en temps réel
   - Colonne "Owner" montrant le propriétaire mappé

### Test 3: Utiliser le modèle Jobs existant

```python
from reporting.models import Jobs

# Récupérer un job existant
job = Jobs.objects.filter(flowr_job_id__isnull=False).first()

# Accéder aux données flowr (nouvelles méthodes ajoutées)
flowr_data = job.get_flowr_job_data()
print(f"Données flowr: {flowr_data}")

# Vérifier si actif
print(f"Actif: {job.is_flowr_active}")

# Créateur
creator = job.get_flowr_creator_info()
print(f"Créateur: {creator}")
```

## Étape 7: Vérification complète

Créez un script de test:

```bash
python manage.py shell -c "
from job_relations.models import JobRelation

# Stats
total = JobRelation.objects.count()
with_flowr = JobRelation.objects.filter(flowr_job_id__isnull=False).count()
print(f'Total jobs: {total}')
print(f'Jobs avec mapping flowr: {with_flowr}')
print(f'Pourcentage: {with_flowr/total*100:.1f}%')

# Test d'un job
job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()
if job:
    print(f'\\nTest job: {job.NUMBER}')
    flowr = job.flowr_job
    if flowr:
        print(f'  ✓ Accès flowr OK')
    owner = job.get_django_owner_info()
    if owner:
        print(f'  ✓ Mapping propriétaire OK: {owner[\"username\"]}')
"
```

## Dépannage

### Erreur: "Table doesn't exist"

```bash
# Vérifier que la table existe dans flowr_db
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -e "SHOW TABLES LIKE 'job';"
```

### Erreur: "Connection refused"

```bash
# Vérifier que les conteneurs sont en cours d'exécution
docker ps

# Redémarrer si nécessaire
docker-compose restart
```

### Erreur: "Access denied"

```bash
# Vérifier les permissions
docker exec -it naboo-flowr_db-1 mariadb -u root -pflowr_db -e "GRANT ALL PRIVILEGES ON flowr_db.* TO 'flowr_db'@'%'; FLUSH PRIVILEGES;"
```

### Import très lent

Si l'import de flowr_prod.sql.gz prend trop de temps:

```yaml
# Ajouter ces options dans docker-compose.yml sous flowr_db:
command: --innodb-buffer-pool-size=256M --max-allowed-packet=64M --wait-timeout=28800
```

Puis redémarrer:

```bash
docker-compose down
docker-compose up -d
```

## Commandes utiles

```bash
# Voir les logs Docker
docker-compose logs -f flowr_db

# Se connecter directement à la base flowr
docker exec -it naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db

# Recréer les mappings utilisateurs
python manage.py create_user_mappings

# Vérifier la configuration Django
python manage.py check

# Lancer le serveur de développement
python manage.py runserver 0.0.0.0:8000
```

## Support

Pour plus d'informations, consultez:
- `job_relations/README.md` - Documentation de l'app
- `CROSS_DATABASE_SETUP_PROMPT.md` - Guide de référence complet

