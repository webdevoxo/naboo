# Implémentation de la sauvegarde des temps - Bulk Entry

## 📊 Décisions prises

### **1. Section 2 : Mes Jobs (Chef de Projet)**
- **Département** : Département de l'utilisateur connecté (via DeptUsers)
- **Catégorie de coût** : Menu déroulant à ajouter (liée au département de l'user)
- **Mode hebdomadaire** : 1 seule entrée pour toute la semaine

### **2. Section 3 : Temps Administratifs**
- **Client** : `NF_GENERIQUE` (obligatoire)
- **Job Number** : `JOB_NF` (obligatoire)
- **Département** : NF (département administratif)

---

## 🗂️ Structure de la table JobLogs

```sql
CREATE TABLE JobLogs (
    idx VARCHAR(200) PRIMARY KEY,           -- Clé unique
    DEPTID VARCHAR(255),                    -- ID département (texte, pas FK)
    COSTCAT VARCHAR(255),                   -- Catégorie de coût
    REV TEXT,                               -- Révision
    CLIENT VARCHAR(255),                    -- Client
    PROJECT VARCHAR(255),                   -- Projet
    NUMBER VARCHAR(255),                    -- Numéro du job
    DESCRIPTION VARCHAR(255),               -- Description
    USER VARCHAR(255),                      -- Utilisateur
    START VARCHAR(255),                     -- Date/heure début
    END_DATE VARCHAR(255),                  -- Date/heure fin
    BT VARCHAR(255),                        -- Temps au format HH:MM
    COMMENT VARCHAR(255),                   -- Commentaire
    UPDATED_AT TIMESTAMP,                   -- Auto-update
    flowr_job_id INT                        -- ID du job flowr
);
```

### **Points clés :**
- ⚠️ `BT` est au format **HH:MM** (ex: "08:30", "02:15")
- ⚠️ `DEPTID` est un **VARCHAR** (pas une ForeignKey)
- ⚠️ `START` et `END_DATE` contiennent des dates au format texte

---

## 🎯 Mapping des données

### **Section 2 : Mes Jobs (Chef de Projet)**

```python
# Pour chaque job avec du temps saisi
Joblogs.objects.create(
    # Clé unique
    idx = f"{username}_{start_date}_{job.number}_{timestamp}",
    
    # Département de l'utilisateur (premier département trouvé)
    DEPTID = str(user_dept_id),  # Ex: "5", "9", "14"
    
    # Catégorie de coût (sélectionnée par l'utilisateur)
    COSTCAT = selected_costcat,  # Ex: "design", "dev", etc.
    
    # Informations du job
    CLIENT = job.client,
    PROJECT = job.project,
    NUMBER = job.number,
    DESCRIPTION = job.title,
    
    # Utilisateur
    USER = request.user.username,
    
    # Dates (format texte)
    START = start_date,      # Ex: "2025-01-15"
    END_DATE = end_date,     # Ex: "2025-01-19"
    
    # Temps au format HH:MM
    BT = f"{hours:02d}:{minutes:02d}",  # Ex: "08:30"
    
    # Commentaire
    COMMENT = comment,
    
    # ID du job flowr
    flowr_job_id = job.flowr_job_id
)
```

---

### **Section 3 : Temps Administratifs**

```python
# Pour chaque ligne de temps admin
Joblogs.objects.create(
    # Clé unique
    idx = f"{username}_{start_date}_{costcat}_{timestamp}",
    
    # Département NF
    DEPTID = "5",  # ID du département NF (à vérifier)
    
    # Catégorie de coût sélectionnée
    COSTCAT = costcat,  # Ex: "01:Reunion"
    
    # Job NF obligatoire
    CLIENT = "NF_GENERIQUE",
    PROJECT = "",  # Vide
    NUMBER = "JOB_NF",
    DESCRIPTION = "",
    
    # Utilisateur
    USER = request.user.username,
    
    # Dates
    START = start_date,
    END_DATE = end_date,
    
    # Temps au format HH:MM
    BT = f"{hours:02d}:{minutes:02d}",
    
    # Commentaire
    COMMENT = comment,
    
    # Pas de flowr_job_id pour les temps admin
    flowr_job_id = None
)
```

---

## 🔄 Format du temps BT

### **Conversion heures + minutes → HH:MM**

```python
def format_time_bt(hours, minutes):
    """
    Convertit heures et minutes en format HH:MM
    
    Examples:
        format_time_bt(8, 0)  → "08:00"
        format_time_bt(2, 15) → "02:15"
        format_time_bt(0, 45) → "00:45"
    """
    h = int(hours)
    m = int(minutes)
    return f"{h:02d}:{m:02d}"
```

---

## 🔑 Génération de la clé primaire idx

```python
import hashlib
from datetime import datetime

def generate_idx(username, date, identifier):
    """
    Génère un idx unique
    
    Args:
        username: Nom d'utilisateur
        date: Date (YYYY-MM-DD)
        identifier: Job number ou costcat
    
    Returns:
        String unique de max 200 caractères
    """
    timestamp = datetime.now().timestamp()
    unique_str = f"{username}_{date}_{identifier}_{timestamp}"
    
    # Option 1 : Hash MD5 (32 caractères)
    return hashlib.md5(unique_str.encode()).hexdigest()
    
    # Option 2 : String directe (si < 200 caractères)
    # return unique_str[:200]
```

---

## 📋 Modifications à apporter à l'interface

### **Section 2 : Ajouter un sélecteur de catégorie de coût**

Modifier le template pour ajouter une colonne "Catégorie" :

```html
<thead>
    <tr>
        <th>Client</th>
        <th>Projet</th>
        <th>Numéro</th>
        <th>Titre</th>
        <th>Catégorie</th>  ← NOUVEAU
        <th>Heures</th>
        <th>Minutes</th>
        <th>Commentaires</th>
    </tr>
</thead>
<tbody>
    {% for job in my_jobs %}
    <tr>
        <td>{{ job.client }}</td>
        <td>{{ job.project }}</td>
        <td>{{ job.number }}</td>
        <td>{{ job.title }}</td>
        <td>
            <!-- NOUVEAU : Sélecteur de catégorie -->
            <select class="form-control costcat-select-job" 
                    name="costcat_job_{{ job.id }}" 
                    id="costcat_job_{{ job.id }}">
                <option value="">-- Sélectionner --</option>
                <!-- Options chargées dynamiquement selon le dept de l'user -->
            </select>
        </td>
        <td>
            <input type="number" class="form-control hours-input-job" ...>
        </td>
        <td>
            <select class="form-control minutes-input-job" ...>
        </td>
        <td>
            <input type="text" class="form-control" ...>
        </td>
    </tr>
    {% endfor %}
</tbody>
```

### **JavaScript : Charger les catégories de coût pour l'utilisateur**

```javascript
$(document).ready(function() {
    // Charger les catégories de coût pour le département de l'utilisateur
    loadCostCatsForUser();
});

function loadCostCatsForUser() {
    // Récupérer le premier département de l'utilisateur
    const userDeptId = '{{ depts.0.1 }}';  // Premier dept de la liste
    
    $.ajax({
        url: '{% url "logsaver:get_cost_cats" %}',
        method: 'POST',
        data: {
            'dept': userDeptId,
            'csrfmiddlewaretoken': '{{ csrf_token }}'
        },
        success: function(response) {
            // Remplir tous les sélecteurs de catégorie
            $('.costcat-select-job').each(function() {
                $(this).html(response);
            });
        }
    });
}
```

---

## 🔧 Code complet de la vue de sauvegarde

```python
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from reporting.models import Joblogs, Jobs, Deptusers
from datetime import datetime
import hashlib
import json

@login_required(login_url='reporting:login_main')
@require_POST
def save_bulk_logs(request):
    """
    Sauvegarde les temps en bulk (Section 2 + Section 3)
    """
    try:
        # Parser les données JSON
        data = json.loads(request.body)
        
        username = request.user.username
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        my_jobs_lines = data.get('my_jobs_lines', [])
        admin_lines = data.get('admin_lines', [])
        
        # Récupérer le département de l'utilisateur
        user_dept = Deptusers.objects.filter(user=request.user).first()
        if not user_dept:
            return JsonResponse({
                'success': False,
                'error': 'Aucun département trouvé pour cet utilisateur'
            }, status=400)
        
        user_dept_id = str(user_dept.deptid.deptid)
        
        saved_count = 0
        errors = []
        
        # Section 2 : Mes Jobs (Chef de Projet)
        for job_line in my_jobs_lines:
            try:
                job = Jobs.objects.get(id=job_line['job_id'])
                
                # Convertir heures + minutes en HH:MM
                hours = int(job_line['hours'])
                minutes = int(job_line['minutes'])
                bt = f"{hours:02d}:{minutes:02d}"
                
                # Générer idx unique
                timestamp = datetime.now().timestamp()
                unique_str = f"{username}_{start_date}_{job.number}_{timestamp}"
                idx = hashlib.md5(unique_str.encode()).hexdigest()
                
                # Créer l'entrée
                Joblogs.objects.create(
                    idx=idx,
                    deptid_id=user_dept_id,
                    costcat=job_line.get('costcat', ''),
                    client=job.client,
                    project=job.project,
                    number=job.number,
                    description=job.title,
                    user=username,
                    start=start_date,
                    end_date=end_date,
                    bt=bt,
                    comment=job_line.get('comment', ''),
                    flowr_job_id=job.flowr_job_id
                )
                saved_count += 1
                
            except Exception as e:
                errors.append(f"Erreur job {job_line['job_id']}: {str(e)}")
        
        # Section 3 : Temps Administratifs
        # Département NF
        nf_dept_id = "5"  # À vérifier selon votre configuration
        
        for admin_line in admin_lines:
            try:
                # Convertir heures + minutes en HH:MM
                hours = int(admin_line['hours'])
                minutes = int(admin_line['minutes'])
                bt = f"{hours:02d}:{minutes:02d}"
                
                # Générer idx unique
                timestamp = datetime.now().timestamp()
                unique_str = f"{username}_{start_date}_{admin_line['costcat']}_{timestamp}"
                idx = hashlib.md5(unique_str.encode()).hexdigest()
                
                # Créer l'entrée
                Joblogs.objects.create(
                    idx=idx,
                    deptid_id=nf_dept_id,
                    costcat=admin_line['costcat'],
                    client="NF_GENERIQUE",
                    project="",
                    number="JOB_NF",
                    description="",
                    user=username,
                    start=start_date,
                    end_date=end_date,
                    bt=bt,
                    comment=admin_line.get('comment', ''),
                    flowr_job_id=None
                )
                saved_count += 1
                
            except Exception as e:
                errors.append(f"Erreur admin {admin_line['costcat']}: {str(e)}")
        
        # Réponse
        if errors:
            return JsonResponse({
                'success': True,
                'count': saved_count,
                'errors': errors,
                'message': f'{saved_count} entrées sauvegardées avec {len(errors)} erreur(s)'
            })
        else:
            return JsonResponse({
                'success': True,
                'count': saved_count,
                'message': f'{saved_count} entrées sauvegardées avec succès'
            })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
```

---

## 📝 Checklist d'implémentation

### **1. Template (bulk_entry.html)**
- [ ] Ajouter colonne "Catégorie" dans Section 2
- [ ] Ajouter `<select>` pour chaque job
- [ ] Charger les catégories au chargement de la page

### **2. JavaScript**
- [ ] Fonction `loadCostCatsForUser()`
- [ ] Collecter `costcat` dans `myJobsLines`
- [ ] Modifier l'appel AJAX pour envoyer JSON

### **3. Backend (views.py)**
- [ ] Créer la vue `save_bulk_logs()`
- [ ] Gérer les 2 sections
- [ ] Convertir heures+minutes → HH:MM
- [ ] Générer idx unique
- [ ] Gérer les erreurs

### **4. URLs (urls.py)**
- [ ] Ajouter la route `/bulk/save/`

### **5. Tests**
- [ ] Tester sauvegarde Section 2
- [ ] Tester sauvegarde Section 3
- [ ] Vérifier format BT (HH:MM)
- [ ] Vérifier que CLIENT=NF_GENERIQUE et NUMBER=JOB_NF pour Section 3

---

## ⚠️ Points d'attention

1. **DEPTID pour Section 3** : Vérifier l'ID du département NF
   ```python
   nf_dept = Depts.objects.get(name='NF')
   nf_dept_id = str(nf_dept.deptid)
   ```

2. **Format BT** : Toujours HH:MM, pas de décimales
   
3. **Job NF** : Utiliser le bon job avec `CLIENT=NF_GENERIQUE`
   
4. **Clé idx** : Unique, max 200 caractères

5. **Validation** : Vérifier que la catégorie de coût est sélectionnée pour Section 2

