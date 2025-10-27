# Structure de sauvegarde des temps - Bulk Entry

## 📊 Table de destination : `naboo_staging.JobLogs`

Les temps saisis dans l'interface Bulk Entry seront sauvegardés dans la table **`JobLogs`**.

---

## 🗂️ Structure du modèle `Joblogs`

```python
class Joblogs(models.Model):
    idx = models.CharField(primary_key=True, max_length=200)  # Clé unique
    
    # Département
    deptid = models.ForeignKey(to='Depts', to_field='deptid', db_column='deptid')
    
    # Catégorie de coût
    costcat = models.CharField(db_column='COSTCAT', max_length=255, blank=True)
    
    # Informations du job
    client = models.CharField(db_column='CLIENT', blank=True, max_length=255)
    project = models.CharField(db_column='PROJECT', blank=True, max_length=255)
    number = models.CharField(db_column='NUMBER', blank=True, max_length=255)
    description = models.CharField(db_column='DESCRIPTION', max_length=255, blank=True, null=True)
    
    # Utilisateur
    user = models.CharField(db_column='USER', max_length=255, blank=True)
    
    # Dates
    start = models.CharField(db_column='START', max_length=255, blank=True)
    end_date = models.CharField(db_column='END_DATE', max_length=255, blank=True)
    
    # Temps (BT = Billable Time en heures décimales)
    bt = models.CharField(db_column='BT', max_length=255, blank=True)
    
    # Commentaire
    comment = models.CharField(db_column='COMMENT', max_length=255, blank=True, null=True)
    
    # Timestamp
    updated_at = models.DateTimeField(auto_now=True)
```

---

## 🎯 Mapping des données

### **Section 2 : Mes Jobs (Chef de Projet)**

Pour chaque job avec du temps saisi, créer une entrée `Joblogs` :

```python
Joblogs.objects.create(
    # Clé unique : user_date_jobnumber
    idx = f"{username}_{start_date}_{job.number}",
    
    # Département du job
    deptid = job.deptid,  # Récupéré depuis Jobs.deptid
    
    # Catégorie = vide ou "PRODUCTION" (à définir)
    costcat = "",  
    
    # Informations du job (depuis Jobs)
    client = job.client,
    project = job.project,
    number = job.number,
    description = job.title,
    
    # Utilisateur connecté
    user = request.user.username,
    
    # Dates
    start = start_date,  # Format YYYY-MM-DD
    end_date = end_date,  # Format YYYY-MM-DD
    
    # Temps en heures décimales
    bt = hours + (minutes / 60),  # Ex: 2h15 = 2.25
    
    # Commentaire saisi
    comment = comment_field
)
```

---

### **Section 3 : Temps Administratifs**

Pour chaque ligne de temps admin avec une catégorie sélectionnée :

```python
Joblogs.objects.create(
    # Clé unique : user_date_costcat
    idx = f"{username}_{start_date}_{costcat_code}",
    
    # Département NF
    deptid = nf_dept_id,  # ID du département NF
    
    # Catégorie de coût sélectionnée
    costcat = costcat,  # Ex: "01:Reunion"
    
    # Pas de job spécifique
    client = "NF",  # Ou vide
    project = "",
    number = "",
    description = "",
    
    # Utilisateur connecté
    user = request.user.username,
    
    # Dates
    start = start_date,
    end_date = end_date,
    
    # Temps en heures décimales
    bt = hours + (minutes / 60),
    
    # Commentaire saisi
    comment = comment_field
)
```

---

## 🔑 Génération de la clé primaire `idx`

La clé `idx` doit être **unique** pour éviter les doublons.

### **Stratégie proposée :**

```python
# Pour Section 2 (Mes Jobs)
idx = f"{username}_{start_date}_{job_number}_{timestamp}"

# Pour Section 3 (Temps Administratifs)
idx = f"{username}_{start_date}_{costcat}_{timestamp}"

# Exemple :
# "JMSA_2025-01-15_JOB-20619_1642593847"
# "JMSA_2025-01-15_01:Reunion_1642593848"
```

### **Alternative (plus simple) :**

```python
import hashlib
import time

# Générer un hash unique
unique_string = f"{username}_{start_date}_{job_number}_{time.time()}"
idx = hashlib.md5(unique_string.encode()).hexdigest()[:20]
```

---

## 📅 Gestion des dates

### **Format attendu :**
- `start` : Date de début au format `YYYY-MM-DD`
- `end_date` : Date de fin au format `YYYY-MM-DD`

### **Modes de saisie :**

#### **Mode Journalier :**
```python
start = end_date = "2025-01-15"  # Même jour
```

#### **Mode Hebdomadaire :**
```python
start = "2025-01-15"  # Lundi
end_date = "2025-01-19"  # Vendredi
```

**Note** : Pour le mode hebdomadaire, le temps est réparti automatiquement ou on crée une seule entrée pour toute la semaine ?

---

## ⏱️ Format du temps `bt`

Le champ `bt` stocke le temps en **heures décimales**.

### **Conversion :**
```python
hours = int(hours_input)
minutes = int(minutes_input)

bt = hours + (minutes / 60)

# Exemples :
# 2h00 → 2.0
# 2h15 → 2.25
# 2h30 → 2.5
# 2h45 → 2.75
# 8h00 → 8.0
```

---

## 🔄 Exemple complet de sauvegarde

```python
from reporting.models import Joblogs, Jobs, Depts
from datetime import datetime
import hashlib

def save_bulk_timesheets(request, data):
    """
    Sauvegarder les temps en bulk
    
    data = {
        'start_date': '2025-01-15',
        'end_date': '2025-01-19',
        'my_jobs_lines': [
            {
                'job_id': 123,
                'flowr_job_id': 32913,
                'hours': 8,
                'minutes': 0,
                'comment': 'Développement'
            },
            ...
        ],
        'dept_id': 5,  # NF
        'admin_lines': [
            {
                'costcat': '01:Reunion',
                'hours': 2,
                'minutes': 30,
                'comment': 'Meeting client'
            },
            ...
        ]
    }
    """
    
    username = request.user.username
    start_date = data['start_date']
    end_date = data['end_date']
    saved_count = 0
    
    # Section 2 : Mes Jobs
    for job_line in data['my_jobs_lines']:
        job = Jobs.objects.get(id=job_line['job_id'])
        
        # Calculer le temps total en heures décimales
        bt = float(job_line['hours']) + (float(job_line['minutes']) / 60)
        
        # Générer l'idx unique
        unique_str = f"{username}_{start_date}_{job.number}_{datetime.now().timestamp()}"
        idx = hashlib.md5(unique_str.encode()).hexdigest()[:50]
        
        # Créer l'entrée Joblogs
        Joblogs.objects.create(
            idx=idx,
            deptid_id=job.deptid,  # ForeignKey
            costcat="",
            client=job.client,
            project=job.project,
            number=job.number,
            description=job.title,
            user=username,
            start=start_date,
            end_date=end_date,
            bt=str(bt),
            comment=job_line['comment']
        )
        saved_count += 1
    
    # Section 3 : Temps Administratifs
    nf_dept = Depts.objects.get(deptid=data['dept_id'])
    
    for admin_line in data['admin_lines']:
        # Calculer le temps total
        bt = float(admin_line['hours']) + (float(admin_line['minutes']) / 60)
        
        # Générer l'idx unique
        unique_str = f"{username}_{start_date}_{admin_line['costcat']}_{datetime.now().timestamp()}"
        idx = hashlib.md5(unique_str.encode()).hexdigest()[:50]
        
        # Créer l'entrée Joblogs
        Joblogs.objects.create(
            idx=idx,
            deptid=nf_dept,
            costcat=admin_line['costcat'],
            client="NF",
            project="",
            number="",
            description="",
            user=username,
            start=start_date,
            end_date=end_date,
            bt=str(bt),
            comment=admin_line['comment']
        )
        saved_count += 1
    
    return {
        'success': True,
        'count': saved_count,
        'message': f'{saved_count} entrées sauvegardées'
    }
```

---

## ❓ Questions à clarifier

### **1. Gestion du département pour Section 2**

Les jobs dans `Jobs` ont un champ `deptid` (TextField, pas ForeignKey).

**Options :**
- A. Utiliser le département du job (`Jobs.deptid`)
- B. Utiliser le département de l'utilisateur connecté
- C. Utiliser toujours "NF" pour les temps admin uniquement

**À décider** : Quelle est la bonne logique métier ?

---

### **2. Catégorie de coût pour Section 2**

Pour les jobs de chef de projet, quelle catégorie mettre ?

**Options :**
- A. Laisser vide (`costcat=""`)
- B. Mettre une catégorie par défaut comme "PRODUCTION"
- C. Demander à l'utilisateur de choisir une catégorie

**À décider** : Quelle est la règle métier ?

---

### **3. Mode hebdomadaire**

Quand l'utilisateur saisit en mode hebdomadaire :

**Options :**
- A. Créer **1 seule entrée** avec `start` = lundi et `end_date` = vendredi
- B. Créer **5 entrées** (une par jour) avec le temps réparti
- C. Créer **1 entrée par jour** en demandant la répartition

**À décider** : Comment gérer le mode hebdomadaire ?

---

### **4. Gestion des doublons**

Si l'utilisateur sauvegarde 2 fois pour la même journée :

**Options :**
- A. **Vérifier avant** : Si `idx` existe déjà, mettre à jour au lieu de créer
- B. **Écraser** : Supprimer les anciennes entrées pour cette période, puis créer
- C. **Bloquer** : Empêcher la sauvegarde si des entrées existent déjà

**À décider** : Comment gérer les doublons ?

---

## 🎯 Prochaines étapes

1. **Clarifier les questions** ci-dessus avec la logique métier
2. **Créer la vue Django** pour sauvegarder (`save_bulk_logs`)
3. **Créer l'URL** : `path('bulk/save/', views.save_bulk_logs, name='save_bulk_logs')`
4. **Modifier le JavaScript** : Remplacer l'alert par un vrai appel AJAX
5. **Tester** avec des données réelles
6. **Gérer les erreurs** et afficher des messages à l'utilisateur

