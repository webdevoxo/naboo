# Migration vers l'app bulk_entry - Résumé complet

**Date** : 24 octobre 2025  
**Action** : Création d'une app Django séparée pour Bulk Entry

---

## ✅ **Modifications effectuées**

### **1. Nouvelle app Django créée**
```bash
python manage.py startapp bulk_entry
```

**Structure** :
```
bulk_entry/
├── __init__.py
├── apps.py
├── admin.py
├── models.py
├── tests.py
├── views.py              # Vue index() et save_bulk_logs()
├── urls.py               # Routes /bulk/ et /bulk/save/
├── templates/
│   └── bulk_entry/
│       └── index.html    # Interface complète (900 lignes)
├── migrations/
│   └── __init__.py
└── README.md             # Documentation de l'app
```

---

### **2. Fichiers modifiés**

#### **`naboo/settings.py`**
```python
INSTALLED_APPS = [
    ...
    'bulk_entry.apps.BulkEntryConfig',  # ← Ajouté
    ...
]
```

#### **`naboo/urls.py`**
```python
urlpatterns = [
    ...
    path('bulk/', include('bulk_entry.urls')),  # ← Ajouté
]
```

#### **`logsaver/urls.py`**
```python
# Ligne commentée (ancienne route)
# path('bulk/', views.bulk_timesheet_entry, name='bulk_entry'),
```

#### **`logsaver/views.py`**
- ✅ Fonction `bulk_timesheet_entry()` conservée (pour référence)
- ✅ Fonction `get_jobs()` modifiée (support `show_title`, filtrage client seul)

#### **`logsaver/templates/logsaver/job.html`**
```html
<!-- Support du paramètre show_title -->
<option value="{{job.number}}" data-title="{{job.title}}">
    {% if show_title %}{{ job.title }}{% else %}{{ job.number }}{% endif %}
</option>
```

---

### **3. Fichiers supprimés**
- ❌ `/logsaver/templates/logsaver/bulk_entry.html` (déplacé vers bulk_entry)

---

## 🔗 **Nouvelles URLs**

| Ancienne URL | Nouvelle URL | Description |
|--------------|--------------|-------------|
| `/savelogs/bulk/` | `/bulk/` | Interface bulk entry |
| N/A | `/bulk/save/` | Sauvegarde (à implémenter) |

---

## 📦 **Avantages de cette structure**

### **1. Isolation complète**
- ✅ App autonome et indépendante
- ✅ Peut être déployée/testée séparément
- ✅ Facile à désactiver (commenter dans INSTALLED_APPS)

### **2. Déploiement simplifié**
Pour déployer en production :
1. Copier le dossier `bulk_entry/`
2. Ajouter 2 lignes dans `settings.py` et `urls.py`
3. Redémarrer Django
4. ✅ Terminé !

### **3. Maintenance facilitée**
- ✅ Tout le code bulk_entry dans un seul dossier
- ✅ Pas de mélange avec logsaver
- ✅ Documentation intégrée (README.md)

### **4. Réutilisabilité**
- ✅ Peut être réutilisée dans d'autres projets Django
- ✅ Dépendances clairement identifiées

---

## 🎯 **Dépendances de l'app**

### **Apps Django** :
- `reporting` : Models (Jobs, Joblogs, Depts, Clients, Costcats)
- `user_mapping` : Model UserMapping
- `logsaver` : Vues AJAX (get_cost_cats, get_jobs, get_projects)

### **Bases de données** :
- `naboo_staging` (default) : JobLogs, Jobs, user_mapping
- `flowr_db` : job, client, project, users

---

## 🚀 **Déploiement en production**

### **Checklist** :

1. **Copier l'app** :
   ```bash
   scp -r bulk_entry/ user@prod:/path/to/naboo/
   ```

2. **Modifier settings.py** :
   ```python
   INSTALLED_APPS = [
       ...
       'bulk_entry.apps.BulkEntryConfig',
   ]
   ```

3. **Modifier urls.py** :
   ```python
   urlpatterns = [
       ...
       path('bulk/', include('bulk_entry.urls')),
   ]
   ```

4. **Redémarrer Django** :
   ```bash
   sudo systemctl restart gunicorn  # ou uwsgi, selon config
   ```

5. **Tester** :
   ```
   https://prod.domain.com/bulk/
   ```

6. **Vérifier les logs** :
   ```bash
   tail -f /var/log/django/error.log
   ```

---

## 📁 **Fichiers de documentation**

| Fichier | Description |
|---------|-------------|
| `bulk_entry/README.md` | Documentation de l'app |
| `BULK_ENTRY_MODIFICATIONS.md` | Récapitulatif des modifications |
| `ARCHITECTURE_2_BASES.md` | Architecture dual-database |
| `LOGIQUE_AFFICHAGE_JOBS.md` | Logique d'affichage |
| `MIGRATION_VERS_BULK_ENTRY_APP.md` | Ce fichier |

---

## ⚠️ **Notes importantes**

### **1. Ancienne route commentée**
```python
# logsaver/urls.py
# path('bulk/', views.bulk_timesheet_entry, name='bulk_entry'),
```
**Raison** : Éviter les conflits, mais garder pour référence

### **2. Fonction dans logsaver/views.py**
La fonction `bulk_timesheet_entry()` est toujours dans `logsaver/views.py` mais **non utilisée**.
**Raison** : Référence pour debug/comparaison

### **3. Template job.html modifié**
Le template `logsaver/templates/logsaver/job.html` a été modifié pour supporter `show_title`.
**Impact** : Peut affecter d'autres vues qui utilisent ce template (à tester)

---

## ✅ **Résultat final**

**Ancienne structure** :
```
logsaver/
├── views.py (bulk_timesheet_entry)
├── urls.py (route /bulk/)
└── templates/logsaver/bulk_entry.html
```

**Nouvelle structure** :
```
bulk_entry/                    ← App séparée
├── views.py (index)
├── urls.py (routes)
└── templates/bulk_entry/index.html

logsaver/                      ← Inchangée (sauf route commentée)
├── views.py (get_cost_cats, get_jobs, etc.)
└── urls.py
```

**Nouvelle URL** : `http://127.0.0.1:8000/bulk/`

---

## 🎯 **Prochaines étapes**

- [ ] Implémenter `save_bulk_logs()` dans `bulk_entry/views.py`
- [ ] Tester la sauvegarde des temps
- [ ] Tests unitaires
- [ ] Déploiement en production

