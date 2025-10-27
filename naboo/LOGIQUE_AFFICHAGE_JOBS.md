# Synthèse : Logique d'affichage des jobs actifs

## 🔍 **Logique actuelle dans `bulk_timesheet_entry` (views.py)**

### **Étape 1 : Récupérer le flowr_user_id de l'utilisateur connecté**
```python
user_mapping = UserMapping.objects.get(user=request.user)
flowr_user_id = user_mapping.flowr_user_id
# Exemple : flowr_user_id = 10
```

**Base de données** : `naboo_staging.user_mapping`
**Requête SQL équivalente** :
```sql
SELECT flowr_user_id 
FROM user_mapping 
WHERE user_id = <django_user_id>
```

---

### **Étape 2 : Récupérer tous les jobs de l'utilisateur dans naboo_staging**
```python
my_jobs_queryset = Jobs.objects.filter(
    flowr_user_id=flowr_user_id
).exclude(flowr_job_id__isnull=True)
```

**Base de données** : `naboo_staging.Jobs`
**Requête SQL équivalente** :
```sql
SELECT * 
FROM Jobs 
WHERE flowr_user_id = 10 
  AND flowr_job_id IS NOT NULL
```

**Résultat actuel** : 661 jobs

---

### **Étape 3 : Récupérer tous les job IDs actifs dans flowr_db**
```python
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("""
        SELECT id 
        FROM job 
        WHERE state = 1
    """)
    active_flowr_job_ids = [row[0] for row in cursor.fetchall()]
```

**Base de données** : `flowr_db.job`
**Requête SQL** :
```sql
SELECT id 
FROM flowr_db.job 
WHERE state = 1
```

**Résultat actuel** : 337 jobs actifs dans flowr_db

---

### **Étape 4 : Filtrer les jobs naboo par les IDs actifs de flowr**
```python
my_jobs = my_jobs_queryset.filter(
    flowr_job_id__in=active_flowr_job_ids,
    flowr_user_id=flowr_user_id
).order_by('client', 'number')
```

**Requête SQL équivalente** :
```sql
SELECT * 
FROM Jobs 
WHERE flowr_user_id = 10 
  AND flowr_job_id IS NOT NULL
  AND flowr_job_id IN (32913, 32905, 32833, ..., [337 IDs actifs])
ORDER BY client, number
```

---

## ❌ **Problème identifié**

### **Symptôme** :
- Vous voyez des **vieux jobs** qui ne devraient pas être actifs
- Les **8 nouveaux jobs** (20619, 20611, 20540, etc.) ne s'affichent pas ou sont noyés dans la liste

### **Diagnostic** :

#### **Test 1 : Vérifier les doublons**
```sql
-- Dans naboo_staging
SELECT flowr_job_id, COUNT(*) as count
FROM Jobs
WHERE flowr_user_id = 10
GROUP BY flowr_job_id
HAVING count > 1
ORDER BY count DESC
LIMIT 10;
```

**Hypothèse** : Beaucoup de `flowr_job_id` ont 2+ entrées dans naboo.Jobs

---

#### **Test 2 : Vérifier si les nouveaux jobs ont le bon flowr_user_id**
```sql
-- Dans naboo_staging
SELECT id, client, number, title, flowr_job_id, flowr_user_id, active
FROM Jobs
WHERE flowr_job_id IN (32913, 32905, 32833, 32835, 32804, 32772, 32700, 32618)
ORDER BY flowr_job_id;
```

**Résultat observé précédemment** :
Chaque `flowr_job_id` a **2 entrées** :
- Une avec `flowr_user_id=10` ✅
- Une avec `flowr_user_id=NULL` ❌

**Exemple** :
```
flowr_job_id 32913 : 2 jobs
  - ID: 123, number: "422214_2166526_Butrstck_US_Crtn", flowr_user_id: 10 ✅
  - ID: 456, number: "20619", flowr_user_id: NULL ❌
```

---

#### **Test 3 : Vérifier l'état des jobs dans flowr_db**
```sql
-- Dans flowr_db
SELECT id, job_number, name, creator, state
FROM job
WHERE creator = 10
ORDER BY state DESC, created DESC;
```

**Résultat observé** :
- **8 jobs actifs** (state=1) pour creator 10
- IDs : 32913, 32905, 32833, 32835, 32804, 32772, 32700, 32618

---

## 🔧 **Solutions possibles**

### **Solution A : Filtrer aussi sur naboo.Jobs.active**

Ajouter un filtre sur le champ `active` de naboo :

```python
my_jobs = my_jobs_queryset.filter(
    flowr_job_id__in=active_flowr_job_ids,
    flowr_user_id=flowr_user_id,
    active=1  # ← AJOUTER ce filtre
).order_by('client', 'number')
```

**Problème** : Le champ `naboo.Jobs.active` n'est pas fiable (vous l'avez dit).

---

### **Solution B : Filtrer sur la date de création**

Ne garder que les jobs récents :

```python
from datetime import datetime, timedelta

# Jobs créés dans les 2 dernières années
recent_date = datetime.now() - timedelta(days=730)

my_jobs = my_jobs_queryset.filter(
    flowr_job_id__in=active_flowr_job_ids,
    flowr_user_id=flowr_user_id,
    created__gte=recent_date  # Si le champ existe
).order_by('client', 'number')
```

---

### **Solution C : Vérifier la date de création dans flowr_db**

Filtrer aussi par date de création dans flowr :

```python
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("""
        SELECT id 
        FROM job 
        WHERE state = 1 
          AND created >= DATE_SUB(NOW(), INTERVAL 2 YEAR)
    """)
    active_flowr_job_ids = [row[0] for row in cursor.fetchall()]
```

---

### **Solution D : Requête directe cross-database (plus propre)**

Au lieu de 2 requêtes séparées, faire une requête qui joint directement :

```python
from django.db import connection

with connection.cursor() as cursor:
    cursor.execute("""
        SELECT DISTINCT
            j.id,
            j.client,
            j.project,
            j.number,
            j.title,
            j.flowr_job_id,
            j.flowr_user_id
        FROM Jobs j
        WHERE j.flowr_user_id = %s
          AND j.flowr_job_id IS NOT NULL
          AND j.flowr_job_id IN (
              SELECT id 
              FROM flowr_db.job 
              WHERE state = 1
          )
        ORDER BY j.client, j.number
    """, [flowr_user_id])
    
    columns = [col[0] for col in cursor.description]
    my_jobs = [dict(zip(columns, row)) for row in cursor.fetchall()]
```

---

## 🎯 **Question clé**

**Quelle est la vraie source de vérité pour "job actif" ?**

1. ✅ `flowr_db.job.state = 1` (FIABLE selon vous)
2. ❌ `naboo.Jobs.active` (PAS FIABLE selon vous)
3. ❓ Date de création (jobs récents seulement) ?
4. ❓ Autre critère ?

---

## 🔍 **Test diagnostic**

Exécutons cette requête dans Adminer pour voir exactement ce qui est retourné :

```sql
-- Naboo staging
SELECT 
    j.id,
    j.client,
    j.number,
    j.title,
    j.flowr_job_id,
    j.flowr_user_id,
    j.active as naboo_active
FROM Jobs j
WHERE j.flowr_user_id = 10
  AND j.flowr_job_id IS NOT NULL
  AND j.flowr_job_id IN (
      -- IDs actifs dans flowr_db
      32913, 32905, 32833, 32835, 32804, 32772, 32700, 32618
  )
ORDER BY j.flowr_job_id;
```

**Dites-moi combien de lignes cette requête retourne et si ce sont les bons jobs !** 🎯
