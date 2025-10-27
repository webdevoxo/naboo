# 🔒 PROTOCOLE DE DÉSACTIVATION DES CLIENTS INACTIFS

**Date:** 24 octobre 2025  
**Base de données:** `flowr_db` (port 5507)  
**Objectif:** Désactiver les clients actifs sans création de job depuis le 31/12/2022

---

## ⚠️ PRÉCAUTIONS IMPORTANTES

### Avant de commencer :
1. ✅ **Sauvegarde complète** de la base `flowr_db`
2. ✅ **Accès administrateur** à la base de données
3. ✅ **Environnement de test** recommandé pour la première exécution
4. ✅ **Validation métier** des clients à désactiver
5. ✅ **Période de maintenance** prévue (opération < 5 minutes)

### Outils nécessaires :
- PHPMyAdmin, MySQL Workbench, DBeaver, ou ligne de commande MySQL
- Accès au serveur MySQL : `127.0.0.1:5507`
- Identifiants : `root` / `root`

---

## 📋 ÉTAPE 1 : VÉRIFICATION PRÉLIMINAIRE

### 1.1 Compter les clients concernés

```sql
SELECT 
    'VÉRIFICATION: Nombre de clients à désactiver' as etape,
    COUNT(DISTINCT c.id) as nombre_clients
FROM client c
LEFT JOIN job j ON c.id = j.client_id
WHERE c.active = 1
GROUP BY c.id
HAVING MAX(j.created) < '2022-12-31' OR MAX(j.created) IS NULL;
```

**Résultat attendu :** Un nombre de clients  
**Action :** Noter ce nombre pour validation

---

### 1.2 Liste détaillée des clients à désactiver

```sql
SELECT 
    c.id,
    c.name as nom_client,
    c.shortname as code_court,
    COUNT(j.id) as total_jobs,
    MAX(j.created) as dernier_job_cree,
    CASE 
        WHEN MAX(j.created) IS NULL THEN 'Aucun job créé'
        ELSE CONCAT(DATEDIFF(CURDATE(), MAX(j.created)), ' jours d\'inactivité')
    END as statut_inactivite
FROM client c
LEFT JOIN job j ON c.id = j.client_id
WHERE c.active = 1
GROUP BY c.id, c.name, c.shortname
HAVING MAX(j.created) < '2022-12-31' OR MAX(j.created) IS NULL
ORDER BY dernier_job_cree DESC, c.name;
```

**Résultat attendu :** Liste complète avec noms, codes et dates  
**Action :** 
- Exporter en CSV
- Faire valider par le responsable métier
- Vérifier qu'aucun client stratégique n'est dans la liste

---

## 💾 ÉTAPE 2 : SAUVEGARDE DE SÉCURITÉ

### 2.1 Créer une table de backup

```sql
CREATE TABLE IF NOT EXISTS client_backup_20251024 AS
SELECT 
    c.*,
    NOW() as backup_date,
    'Backup avant désactivation massive' as backup_reason
FROM client c
WHERE c.active = 1;
```

**Résultat attendu :** `Query OK, X rows affected`

---

### 2.2 Vérifier le backup

```sql
SELECT 
    'BACKUP: Nombre de clients sauvegardés' as etape,
    COUNT(*) as nombre_clients_backup
FROM client_backup_20251024;
```

**Résultat attendu :** Nombre identique au total de clients actifs  
**Action :** ⚠️ **NE PAS CONTINUER** si le nombre est incorrect

---

### 2.3 Vérifier l'intégrité du backup

```sql
-- Comparer avec la table originale
SELECT 
    (SELECT COUNT(*) FROM client WHERE active = 1) as clients_actifs_original,
    (SELECT COUNT(*) FROM client_backup_20251024) as clients_backup,
    CASE 
        WHEN (SELECT COUNT(*) FROM client WHERE active = 1) = (SELECT COUNT(*) FROM client_backup_20251024)
        THEN '✅ BACKUP OK'
        ELSE '❌ ERREUR BACKUP'
    END as statut;
```

**Résultat attendu :** `✅ BACKUP OK`

---

## 🎯 ÉTAPE 3 : PRÉPARATION DE LA DÉSACTIVATION

### 3.1 Créer une table temporaire avec les IDs à désactiver

```sql
CREATE TEMPORARY TABLE clients_a_desactiver AS
SELECT c.id
FROM client c
LEFT JOIN job j ON c.id = j.client_id
WHERE c.active = 1
GROUP BY c.id
HAVING MAX(j.created) < '2022-12-31' OR MAX(j.created) IS NULL;
```

**Résultat attendu :** `Query OK, X rows affected`

---

### 3.2 Vérifier la table temporaire

```sql
SELECT 
    'TEMP TABLE: IDs à désactiver' as etape,
    COUNT(*) as nombre_ids
FROM clients_a_desactiver;
```

**Résultat attendu :** Nombre identique à l'étape 1.1  
**Action :** Si différent, **ARRÊTER** et vérifier

---

### 3.3 Liste finale avant exécution

```sql
SELECT 
    c.id,
    c.name,
    c.shortname
FROM client c
WHERE c.id IN (SELECT id FROM clients_a_desactiver)
ORDER BY c.name;
```

**Action :** Dernière validation visuelle

---

## 🚀 ÉTAPE 4 : EXÉCUTION DE LA DÉSACTIVATION

### ⚠️ POINT DE NON-RETOUR ⚠️

**Cette requête modifie définitivement la base de données**

```sql
UPDATE client c
SET c.active = 0
WHERE c.id IN (SELECT id FROM clients_a_desactiver);
```

**Résultat attendu :** `Query OK, X rows affected (X changed)`  
**Action :** Noter le nombre exact de lignes modifiées

---

## ✅ ÉTAPE 5 : VÉRIFICATION POST-EXÉCUTION

### 5.1 Vérifier les clients désactivés

```sql
SELECT 
    'POST-UPDATE: Clients désactivés' as etape,
    COUNT(*) as nombre_desactives
FROM client
WHERE active = 0
  AND id IN (SELECT id FROM clients_a_desactiver);
```

**Résultat attendu :** Nombre = nombre de rows affected à l'étape 4

---

### 5.2 Statistiques globales

```sql
SELECT 
    'STATISTIQUES FINALES' as rapport,
    COUNT(*) as total_clients,
    SUM(CASE WHEN active = 1 THEN 1 ELSE 0 END) as clients_actifs,
    SUM(CASE WHEN active = 0 THEN 1 ELSE 0 END) as clients_inactifs,
    ROUND(SUM(CASE WHEN active = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as pourcentage_inactifs
FROM client;
```

**Action :** Comparer avec les statistiques avant désactivation

---

### 5.3 Vérifier qu'aucun client actif n'a été touché par erreur

```sql
SELECT 
    c.id,
    c.name,
    c.active,
    MAX(j.created) as dernier_job
FROM client c
LEFT JOIN job j ON c.id = j.client_id
WHERE c.active = 0
  AND c.id IN (SELECT id FROM clients_a_desactiver)
GROUP BY c.id, c.name, c.active
ORDER BY dernier_job DESC
LIMIT 10;
```

**Résultat attendu :** Tous les `dernier_job` doivent être < 2022-12-31 ou NULL

---

## 📊 ÉTAPE 6 : RAPPORT FINAL

### 6.1 Générer un rapport détaillé

```sql
SELECT 
    'Clients désactivés le ' as description,
    CURDATE() as date_desactivation,
    COUNT(*) as nombre_total,
    MIN(c.name) as premier_client,
    MAX(c.name) as dernier_client
FROM client c
WHERE c.id IN (SELECT id FROM clients_a_desactiver)
  AND c.active = 0;
```

---

### 6.2 Liste des clients désactivés avec historique

```sql
SELECT 
    c.id,
    c.name as nom_client,
    c.shortname as code,
    COUNT(j.id) as total_jobs_historique,
    MAX(j.created) as dernier_job_cree,
    DATEDIFF(CURDATE(), MAX(j.created)) as jours_inactivite
FROM client c
LEFT JOIN job j ON c.id = j.client_id
WHERE c.id IN (SELECT id FROM clients_a_desactiver)
  AND c.active = 0
GROUP BY c.id, c.name, c.shortname
ORDER BY jours_inactivite DESC;
```

**Action :** Exporter ce rapport en CSV et archiver

---

## 🔄 PROCÉDURE DE ROLLBACK (EN CAS D'ERREUR)

### Si vous devez annuler la désactivation :

```sql
-- 1. Vérifier que le backup existe
SELECT COUNT(*) FROM client_backup_20251024;

-- 2. Restaurer les clients depuis le backup
UPDATE client c
INNER JOIN client_backup_20251024 b ON c.id = b.id
SET c.active = b.active
WHERE c.id IN (SELECT id FROM clients_a_desactiver);

-- 3. Vérifier la restauration
SELECT 
    'ROLLBACK: Clients restaurés' as etape,
    COUNT(*) as nombre_restaures
FROM client c
INNER JOIN client_backup_20251024 b ON c.id = b.id
WHERE c.active = 1
  AND c.id IN (SELECT id FROM clients_a_desactiver);
```

**Résultat attendu :** Le nombre de clients restaurés doit correspondre au nombre initial

---

## 🧹 ÉTAPE 7 : NETTOYAGE (À FAIRE APRÈS 30 JOURS)

### Une fois la désactivation validée définitivement :

```sql
-- Supprimer la table temporaire (elle se supprime automatiquement à la fin de la session)
DROP TEMPORARY TABLE IF EXISTS clients_a_desactiver;

-- Conserver le backup pendant au moins 1 mois
-- Décommenter après validation finale (30 jours minimum)
-- DROP TABLE IF EXISTS client_backup_20251024;
```

---

## 📝 CHECKLIST FINALE

### Avant exécution :
- [ ] Backup de la base `flowr_db` effectué
- [ ] Liste des clients validée par le responsable métier
- [ ] Environnement de test validé (si disponible)
- [ ] Période de maintenance confirmée
- [ ] Notification aux équipes envoyée

### Pendant exécution :
- [ ] Étape 1 : Vérification OK
- [ ] Étape 2 : Backup créé et validé
- [ ] Étape 3 : Table temporaire créée
- [ ] Étape 4 : Désactivation exécutée
- [ ] Étape 5 : Vérifications post-exécution OK

### Après exécution :
- [ ] Rapport final exporté et archivé
- [ ] Équipes notifiées de la fin d'opération
- [ ] Tests de non-régression effectués
- [ ] Documentation mise à jour
- [ ] Backup conservé pendant 30 jours minimum

---

## 🆘 CONTACTS EN CAS DE PROBLÈME

**Responsable technique :** JMSA  
**Base de données :** flowr_db (MySQL 5.5.62)  
**Date de création du protocole :** 24 octobre 2025

---

## 📌 NOTES SUPPLÉMENTAIRES

### Critères de désactivation :
- Client actuellement actif (`active = 1`)
- Aucun job créé depuis le 31/12/2022
- Ou aucun job créé du tout

### Impact métier :
- Les clients désactivés n'apparaîtront plus dans les listes déroulantes
- Les jobs existants restent intacts
- Possibilité de réactivation manuelle ultérieure si nécessaire

### Recommandations :
- Exécuter en période de faible activité
- Prévoir 15 minutes pour l'ensemble de la procédure
- Documenter tout comportement anormal
- Conserver les exports CSV pendant 1 an

---

**FIN DU PROTOCOLE**

