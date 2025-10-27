# ✅ Installation User Mapping - Complète

## 📦 Ce qui a été créé

L'app `user_mapping` a été créée avec succès dans votre projet Django NABOO. Voici ce qui a été implémenté :

### 1. Structure de l'app ✅

```
user_mapping/
├── __init__.py
├── apps.py                          # Configuration de l'app
├── models.py                        # Modèle UserMapping
├── admin.py                         # Interface admin Django
├── views.py                         # Views (vide pour l'instant)
├── tests.py                         # Tests unitaires
├── management/
│   ├── __init__.py
│   └── commands/
│       ├── __init__.py
│       ├── create_user_mappings.py      # Créer les mappings
│       ├── update_jobs_mappings.py      # Mettre à jour Jobs
│       ├── revert_user_mapping.py       # Réverter les mappings
│       └── revert_jobs_mapping.py       # Réinitialiser Jobs
├── migrations/
│   ├── __init__.py
│   ├── add_flowr_fields_to_jobs.sql     # Migration SQL pour Jobs
│   └── revert_flowr_fields_from_jobs.sql
├── users.sql.example                # Exemple de format attendu
├── job_1.sql.example                # Exemple de format attendu
├── README.md                        # Documentation complète
├── QUICK_START.md                   # Guide de démarrage rapide
└── INSTALLATION_COMPLETE.md         # Ce fichier
```

### 2. Modifications du projet ✅

**`naboo/settings.py`**
- ✅ Ajout de `'user_mapping.apps.UserMappingConfig'` dans `INSTALLED_APPS`

**`reporting/models.py`**
- ✅ Ajout de `flowr_job_id` au modèle `Jobs`
- ✅ Ajout de `flowr_user_id` au modèle `Jobs`

### 3. Fonctionnalités implémentées ✅

#### Modèle UserMapping
- ✅ Relation OneToOne avec User
- ✅ Champs : `flowr_user_id`, `flowr_username`, `created_at`, `updated_at`
- ✅ Méthode `__str__()` pour affichage lisible

#### Interface Admin Django
- ✅ Admin dédié pour UserMapping avec recherche et filtres
- ✅ Extension de l'admin User avec colonne "Flowr User ID"
- ✅ Inline UserMapping dans l'édition d'un User

#### Commandes de Management

**create_user_mappings**
- ✅ Parse `users.sql` avec regex
- ✅ Matching case-insensitive des usernames
- ✅ Création des mappings UserMapping
- ✅ Options : `--sql-file`, `--dry-run`
- ✅ Gestion des doublons et erreurs

**update_jobs_mappings**
- ✅ Parse `job_1.sql` avec regex
- ✅ Mise à jour de la table Jobs
- ✅ Batch processing pour performances
- ✅ Options : `--sql-file`, `--dry-run`, `--batch-size`
- ✅ Gestion des erreurs et transactions

**revert_user_mapping**
- ✅ Suppression de tous les mappings
- ✅ Options : `--dry-run`, `--no-confirm`
- ✅ Confirmation interactive

**revert_jobs_mapping**
- ✅ Réinitialisation des flowr_user_id et flowr_job_id
- ✅ Options : `--dry-run`, `--no-confirm`
- ✅ Confirmation interactive

#### Migrations SQL
- ✅ Script pour ajouter les colonnes à Jobs
- ✅ Script pour supprimer les colonnes de Jobs
- ✅ Création d'index pour performances

#### Documentation
- ✅ README.md complet (cas d'usage, API, dépannage)
- ✅ QUICK_START.md (guide en 5 étapes)
- ✅ Fichiers .example pour users.sql et job_1.sql
- ✅ Tests unitaires de base

## 🚀 Prochaines étapes

### Étape 1 : Obtenir les fichiers SQL

Vous devez placer les fichiers suivants à la racine du projet :

1. **`users.sql`** - Contenant les utilisateurs flowr
   - Format : `INSERT INTO users VALUES (id, 'username', ...);`
   - Voir `user_mapping/users.sql.example` pour un exemple

2. **`job_1.sql`** - Contenant les jobs avec créateurs
   - Format : `INSERT INTO job_1 VALUES (id, data, data, creator_id, ...);`
   - Voir `user_mapping/job_1.sql.example` pour un exemple

### Étape 2 : Exécuter les migrations

```bash
# 1. Créer la table UserMapping
python manage.py makemigrations user_mapping
python manage.py migrate user_mapping

# 2. Ajouter les colonnes à la table Jobs (SQL manuel)
mysql -h localhost -P 5506 -u naboo_staging -pnaboo_staging naboo_staging < user_mapping/migrations/add_flowr_fields_to_jobs.sql
```

### Étape 3 : Créer les mappings

```bash
# Prévisualiser
python manage.py create_user_mappings --dry-run

# Créer
python manage.py create_user_mappings
```

### Étape 4 : Mettre à jour les Jobs

```bash
# Prévisualiser
python manage.py update_jobs_mappings --dry-run

# Mettre à jour
python manage.py update_jobs_mappings
```

### Étape 5 : Vérifier dans l'admin

```bash
python manage.py runserver
# Ouvrir http://localhost:8000/admin/
```

## 📚 Documentation

- **Guide rapide** : `user_mapping/QUICK_START.md`
- **Documentation complète** : `user_mapping/README.md`
- **Exemples SQL** : `user_mapping/*.sql.example`

## ✅ Critères de succès

Après avoir suivi les étapes, vous devriez avoir :

- ✅ Une table `user_mapping` dans la base de données
- ✅ Des colonnes `flowr_job_id` et `flowr_user_id` dans la table `Jobs`
- ✅ Des enregistrements UserMapping pour chaque utilisateur Django mappé
- ✅ Les Jobs mis à jour avec les flowr_user_id des créateurs
- ✅ Une colonne "Flowr User ID" visible dans l'admin Users
- ✅ Une section "User Mappings" dans l'admin Django

## 🔍 Vérification rapide

```bash
# Compter les mappings
python manage.py shell -c "from user_mapping.models import UserMapping; print(f'Mappings: {UserMapping.objects.count()}')"

# Compter les jobs mappés
python manage.py shell -c "from django.db import connection; c = connection.cursor(); c.execute('SELECT COUNT(*) FROM Jobs WHERE flowr_user_id IS NOT NULL'); print(f'Jobs mappés: {c.fetchone()[0]}')"
```

## ⚠️ Points importants

1. **Fichiers SQL requis** : Vous devez fournir `users.sql` et `job_1.sql`
2. **Migration SQL manuelle** : La table Jobs a `managed = False`
3. **Dry-run** : Toujours tester avec `--dry-run` en premier
4. **Réversibilité** : Toutes les opérations sont réversibles

## 🐛 En cas de problème

1. Vérifier que les fichiers SQL sont au bon format (voir .example)
2. Vérifier que la migration SQL a été exécutée
3. Consulter `user_mapping/README.md` section "Dépannage"
4. Exécuter les commandes avec `--dry-run` pour déboguer

## 📞 Support

- Documentation : `user_mapping/README.md`
- Guide rapide : `user_mapping/QUICK_START.md`
- Exemples : `user_mapping/*.example`

---

**✅ Installation complète !**

Vous pouvez maintenant procéder aux prochaines étapes décrites ci-dessus.

**Date** : Octobre 2025  
**Version** : 1.0  
**Statut** : ✅ Prêt à l'emploi



