# Bulk Entry - Interface de saisie des temps en masse

## 📋 Description

Application Django pour la saisie des temps en bulk (masse) avec support multi-sections :
- **Section 1** : Mes Jobs (RDP/Owner) - Jobs dont l'utilisateur est responsable
- **Section 2** : Autres Jobs (Contributeur) - Saisie manuelle de jobs
- **Section 3** : Temps Administratifs - Temps NF (réunions, formations, etc.)

---

## 🚀 Installation

### **1. L'app est déjà enregistrée dans settings.py**
```python
INSTALLED_APPS = [
    ...
    'bulk_entry.apps.BulkEntryConfig',
    ...
]
```

### **2. Les URLs sont configurées**
```python
# naboo/urls.py
urlpatterns = [
    ...
    path('bulk/', include('bulk_entry.urls')),
]
```

### **3. Dépendances**
- `reporting` : Modèles Jobs, Joblogs, Depts, Clients, Costcats
- `user_mapping` : Modèle UserMapping (lien Django ↔ Flowr)
- `logsaver` : Vues AJAX (get_cost_cats, get_jobs, get_projects)

---

## 🔗 URLs disponibles

| URL | Vue | Description |
|-----|-----|-------------|
| `/bulk/` | `index` | Interface principale de saisie |
| `/bulk/save/` | `save_bulk_logs` | Sauvegarde des temps (TODO) |

---

## 🗂️ Structure des fichiers

```
bulk_entry/
├── __init__.py
├── apps.py
├── views.py                    # Logique métier
├── urls.py                     # Routes de l'app
├── templates/
│   └── bulk_entry/
│       └── index.html          # Interface complète
└── README.md                   # Ce fichier
```

---

## 🔄 Flux de données

### **Affichage (Section 1 : Mes Jobs)**

```
Django User (JMSA)
    ↓
UserMapping → flowr_user_id (10)
    ↓
flowr_db.job WHERE creator=10 AND state=1
    ↓
Enrichissement avec naboo.Jobs (code_affaire, deptid)
    ↓
Template : Affichage de 8 jobs actifs
```

### **Sauvegarde (À implémenter)**

```
Frontend collecte les temps
    ↓
AJAX POST → /bulk/save/
    ↓
Backend valide et sauvegarde dans naboo_staging.JobLogs
    ↓
Réponse JSON (succès/erreur)
```

---

## 📊 Architecture cross-database

### **Base 1 : naboo_staging (default)**
- **Port** : 5506
- **Tables utilisées** :
  - `JobLogs` : Sauvegarde des temps
  - `Jobs` : Enrichissement des jobs flowr
  - `user_mapping` : Mapping Django ↔ Flowr
  - `Depts`, `Clients`, `CostCats`

### **Base 2 : flowr_db**
- **Port** : 5507
- **Tables utilisées** :
  - `job` : Source de vérité pour jobs actifs (state=1)
  - `client` : Noms des clients
  - `project` : Noms des projets
  - `users` : Utilisateurs flowr (creator)

---

## 🎯 Logique métier

### **Section 1 : Mes Jobs (RDP/Owner)**
- **Source** : flowr_db.job (creator = flowr_user_id, state = 1)
- **Affichage** : Client, Titre, Catégorie, Temps, Commentaires
- **Catégories** : Filtrées par département de l'utilisateur

### **Section 2 : Autres Jobs (Contributeur)**
- **Source** : Sélection manuelle (Client → Job)
- **Affichage** : Ligne dynamique avec dropdowns
- **Catégories** : Filtrées par département de l'utilisateur

### **Section 3 : Temps Administratifs**
- **Département** : NF (fixe)
- **Client** : NF_GENERIQUE (fixe)
- **Job** : JOB_NF (fixe)
- **Catégories** : Filtrées par département NF (Réunion, Formation, Admin, Absence)

---

## 💾 Format de sauvegarde

### **Table de destination** : `naboo_staging.JobLogs`

```python
{
    'idx': 'hash_unique',              # Clé primaire
    'deptid': 'dept_utilisateur',      # Département de l'utilisateur
    'costcat': 'design',               # Catégorie saisie
    'client': 'ENERJISA',              # Client depuis flowr
    'project': '',                     # Projet (vide ou flowr)
    'number': '20619',                 # Job number depuis flowr
    'description': 'PITCH_ENERJISA',   # Titre depuis flowr
    'user': 'JMSA',                    # Utilisateur connecté
    'start': '2025-10-24',             # Date de FIN (règle métier)
    'end_date': '2025-10-24',          # Date de FIN
    'bt': '02:30',                     # Temps au format HH:MM
    'comment': 'Commentaire',          # Commentaire saisi
    'flowr_job_id': 32913              # Lien vers flowr
}
```

---

## ⚙️ Développement en cours

### **✅ Terminé**
- [x] Interface frontend complète (3 sections)
- [x] Récupération des jobs actifs depuis flowr_db
- [x] Dropdowns en cascade (Client → Job)
- [x] Calcul automatique du total (max 40h)
- [x] Validation frontend
- [x] Collecte des données en JavaScript
- [x] Vue backend `save_bulk_logs()` - IMPLÉMENTÉE
- [x] Sauvegarde dans JobLogs - FONCTIONNELLE
- [x] Gestion des erreurs - IMPLÉMENTÉE
- [x] Messages de confirmation/erreur - IMPLÉMENTÉS

### **🚧 Tests à faire**
- [ ] Tests unitaires
- [ ] Test de sauvegarde Section 1 (Mes Jobs)
- [ ] Test de sauvegarde Section 2 (Autres Jobs)
- [ ] Test de sauvegarde Section 3 (Temps Admin)

---

## 🚀 Déploiement

### **Fichiers à déployer** :
1. **App complète** : `bulk_entry/` (tout le dossier)
2. **Configuration** : Ajouter dans `settings.py` :
   ```python
   INSTALLED_APPS = [
       ...
       'bulk_entry.apps.BulkEntryConfig',
   ]
   ```
3. **URLs** : Ajouter dans `naboo/urls.py` :
   ```python
   path('bulk/', include('bulk_entry.urls')),
   ```

### **Dépendances** :
- Apps : `reporting`, `logsaver`, `user_mapping`
- Bases de données : `naboo_staging` + `flowr_db`
- Aucune migration nécessaire (pas de nouveaux modèles)

---

## 📞 Support

Pour toute question sur cette app, se référer aux documents :
- `/ARCHITECTURE_2_BASES.md`
- `/LOGIQUE_AFFICHAGE_JOBS.md`
- `/BULK_ENTRY_MODIFICATIONS.md`

