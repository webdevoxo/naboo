# Test de la sauvegarde - Bulk Entry

## 🧪 Procédure de test

### **1. Accéder à l'interface**
```
URL : http://127.0.0.1:8000/bulk/
```

### **2. Renseigner les dates**
- Date de début : 2025-10-24
- Date de fin : 2025-10-24

### **3. Saisir un temps (Section 3 - le plus simple)**
- Catégorie : 01:Reunion
- Temps : 01:00
- Commentaire : Test sauvegarde

### **4. Cliquer sur "ENREGISTRER TOUT"**

### **5. Vérifier la console (F12)**
Vous devriez voir :
```
Données à sauvegarder: {
    start_date: "2025-10-24",
    end_date: "2025-10-24",
    section1_lines: [],
    section2_lines: [],
    section3_lines: [{
        costcat: "01:Reunion",
        time: "01:00",
        comment: "Test sauvegarde"
    }]
}
```

Puis :
```
Réponse serveur: {
    success: true,
    count: 1,
    message: "1 entrée(s) sauvegardée(s) avec succès"
}
```

### **6. Vérifier dans la base de données**
```sql
SELECT *
FROM JobLogs
WHERE USER = 'JMSA'
  AND DATE(UPDATED_AT) = CURDATE()
ORDER BY UPDATED_AT DESC;
```

---

## ❌ **Si vous voyez une erreur 403 (CSRF)**

### **Problème** : Token CSRF non envoyé ou invalide

### **Solution** :
Vérifiez dans la console que le header CSRF est bien envoyé :
```
X-CSRFToken: <token>
```

### **Debug** :
Ouvrez la console et tapez :
```javascript
document.cookie
```

Vous devriez voir un cookie `csrftoken`.

---

## ❌ **Si vous voyez une erreur 500 (Serveur)**

### **Vérifiez les logs Django**
Dans le terminal où tourne le serveur, vous devriez voir l'erreur détaillée.

### **Erreurs possibles** :
1. `deptid_id` : Mauvais format (doit être un string)
2. `Depts.DoesNotExist` : Département NF non trouvé
3. `IntegrityError` : idx déjà existant (collision de hash)

---

## ✅ **Test réussi si :**

1. ✅ Message d'alerte "Succès !" apparaît
2. ✅ Bouton devient "ENREGISTRÉ" (grisé)
3. ✅ Champs désactivés
4. ✅ Popup "Voulez-vous saisir de nouveaux temps ?"
5. ✅ Log visible dans la base de données

---

## 🔍 **Commandes de debug**

### **Vérifier les logs récents** :
```bash
python manage.py shell -c "
from reporting.models import Joblogs
logs = Joblogs.objects.filter(user='JMSA').order_by('-updated_at')[:5]
for log in logs:
    print(f'{log.client} | {log.number} | {log.bt} | {log.updated_at}')
"
```

### **Compter les logs d'aujourd'hui** :
```bash
python manage.py shell -c "
from reporting.models import Joblogs
from datetime import datetime
today = datetime.now().date()
count = Joblogs.objects.filter(user='JMSA', start=str(today)).count()
print(f'Logs JMSA pour {today}: {count}')
"
```

