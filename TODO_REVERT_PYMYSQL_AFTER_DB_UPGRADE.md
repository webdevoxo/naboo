# ⚠️ TODO: Revert PyMySQL Direct Connections After Database Upgrade

## 🎯 Purpose of This Document

This documents a **TEMPORARY WORKAROUND** that must be reverted once the remote `flowr_prod` database is upgraded from MariaDB 10.0.22 to MariaDB 10.5 or later.

## 📋 Background

**Current Situation (2025-11-03):**
- Django 5.2 requires MariaDB 10.5+
- Remote `flowr_prod` database is on MariaDB 10.0.22 (legacy)
- **Workaround:** Using direct PyMySQL connections to bypass Django's version check
- **Impact:** 6 Python files modified with 13 connection replacements

**Target Situation (After Upgrade):**
- Remote `flowr_prod` database upgraded to MariaDB 10.5+ or MySQL 8.0+
- Can use Django's native `connections['flowr_db']` again
- Should remove direct PyMySQL connections for cleaner code

## 🚨 When to Revert

**Trigger:** After `flowr_prod` database server is upgraded to:
- MariaDB 10.5 or later, OR
- MySQL 8.0.11 or later

**How to Check Current Version:**
```bash
# On flowr_prod database server:
mysql -u root -p -e "SELECT VERSION();"

# Or from Django:
sudo docker exec naboo-app python manage.py shell
>>> from django.db import connections
>>> with connections['flowr_db'].cursor() as cursor:
...     cursor.execute("SELECT VERSION()")
...     print(cursor.fetchone()[0])
```

## 📦 Files That Need Reverting (6 files, 13 instances)

### 1. `naboo/bulk_entry/views.py`
**Lines:** ~56-90
**Current:** Direct PyMySQL connection in `index()` view
**Revert to:** `connections['flowr_db'].cursor()`

### 2. `naboo/logsaver/views.py`
**Lines:** ~405-440
**Current:** Direct PyMySQL connection in `jobtimer()` view
**Revert to:** `connections['flowr_db'].cursor()`

### 3. `naboo/reporting/models.py`
**Lines:** ~102-144, ~152-190
**Current:** Direct PyMySQL in `get_flowr_job_data()` and `get_flowr_creator_info()`
**Revert to:** `connections['flowr_db'].cursor()`

### 4. `naboo/reporting/management/commands/deactivate_inactive_clients.py`
**Lines:** ~19-28 (helper), ~83-106, ~137-152, ~167-190, ~198-213
**Current:** `get_flowr_connection()` helper + 4 usages
**Revert to:** `connections['flowr_db'].cursor()`

### 5. `naboo/job_relations/management/commands/test_cross_database.py`
**Lines:** ~14-23 (helper), ~51-56, ~93-107, ~115-129
**Current:** `get_flowr_connection()` helper + 3 usages
**Revert to:** `connections['flowr_db'].cursor()`

### 6. `naboo/job_relations/management/commands/create_flowr_user_mappings.py`
**Lines:** ~14-23 (helper), ~40-46
**Current:** `get_flowr_connection()` helper + 1 usage
**Revert to:** `connections['flowr_db'].cursor()`

## 🔄 Revert Pattern

### CURRENT CODE (PyMySQL Direct):
```python
import os
import pymysql

def get_flowr_connection():
    """Get direct PyMySQL connection for MariaDB 10.0+ compatibility"""
    return pymysql.connect(
        host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
        port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
        user=os.environ.get('FLOWR_DB_USER', ''),
        password=os.environ.get('FLOWR_DB_PASSWORD', ''),
        database=os.environ.get('FLOWR_DB_NAME', ''),
        charset='utf8mb4',
    )

# Usage:
flowr_conn = get_flowr_connection()
cursor = flowr_conn.cursor()
cursor.execute("SELECT ...")
results = cursor.fetchall()
cursor.close()
flowr_conn.close()
```

### TARGET CODE (Django Native):
```python
from django.db import connections

# Usage:
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("SELECT ...")
    results = cursor.fetchall()
```

## ✅ Step-by-Step Revert Process

### Step 1: Verify Database Version
```bash
# On flowr_prod server:
mysql -u root -p -e "SELECT VERSION();"
# Must show: MariaDB 10.5+ or MySQL 8.0.11+
```

### Step 2: Create Revert Branch
```bash
cd /var/www/naboo2
git checkout -b revert-pymysql-workaround
```

### Step 3: Revert Each File

For each of the 6 files, replace:

#### Pattern A: Remove imports
```python
# REMOVE these lines:
import os
import pymysql
```

#### Pattern B: Remove helper method
```python
# REMOVE this entire method:
def get_flowr_connection(self):
    """Get direct PyMySQL connection for MariaDB 10.0+ compatibility"""
    return pymysql.connect(...)
```

#### Pattern C: Replace connection usage
```python
# REPLACE:
flowr_conn = self.get_flowr_connection()  # or get_flowr_connection() 
cursor = flowr_conn.cursor()
cursor.execute("SELECT ...")
results = cursor.fetchall()
cursor.close()
flowr_conn.close()

# WITH:
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("SELECT ...")
    results = cursor.fetchall()
```

### Step 4: Re-enable FlowrJob Admin

In `naboo/job_relations/admin.py`:
```python
# UNCOMMENT:
@admin.register(FlowrJob)
class FlowrJobAdmin(admin.ModelAdmin):
    using = 'flowr_db'
    # ... rest of the admin class
```

### Step 5: Test Everything

```bash
# Test management commands:
sudo docker exec naboo-app python manage.py test_cross_database
sudo docker exec naboo-app python manage.py create_user_mappings --dry-run
sudo docker exec naboo-app python manage.py create_flowr_user_mappings --dry-run

# Test web endpoints:
# - http://nabooclient.andco.lan/bulk/
# - http://nabooclient.andco.lan/savelogs/
# - http://nabooclient.andco.lan/admin/job_relations/jobrelation/
# - http://nabooclient.andco.lan/admin/job_relations/flowrjob/
```

### Step 6: Check for Errors

If you see:
```
django.db.utils.NotSupportedError: MariaDB 10.5 or later is required (found 10.0.22)
```

**STOP!** The database wasn't actually upgraded. Roll back changes.

### Step 7: Deploy

```bash
git add -A
git commit -m "revert: Remove PyMySQL workaround after flowr_db upgrade to MariaDB 10.5+"
git push
```

## 🎯 Benefits of Reverting

After revert, you'll have:
- ✅ **Cleaner code** - Django's native connection pooling
- ✅ **Better performance** - Connection reuse via Django
- ✅ **Easier maintenance** - One connection method instead of two
- ✅ **Re-enabled FlowrJob admin** - Can manage flowr jobs directly
- ✅ **Fewer dependencies** - Less explicit PyMySQL usage

## 📊 Verification Checklist

After reverting, verify:

- [ ] All 6 files no longer have direct PyMySQL connections
- [ ] No more `import pymysql` in view files
- [ ] No more `get_flowr_connection()` helper methods
- [ ] All using `with connections['flowr_db'].cursor():`
- [ ] FlowrJob admin is re-enabled
- [ ] `/bulk/` page loads without errors
- [ ] `/savelogs/` page loads without errors
- [ ] Job relations admin works
- [ ] FlowrJob admin works (newly re-enabled)
- [ ] All management commands run successfully

## 🔗 Related Documents

- `PYMYSQL_DIRECT_CONNECTION_MIGRATION.md` - Details of what was changed
- `DEPLOY_CHECKLIST.md` - How to deploy the workaround

## ⏰ Estimated Time for Revert

- **Planning:** 30 minutes (review this document)
- **Implementation:** 2 hours (revert all 6 files)
- **Testing:** 1 hour (verify all endpoints)
- **Total:** ~3.5 hours

## 📝 Notes

- **Keep this document** until the revert is complete
- **Tag the commit** when reverting: `git tag -a flowr-db-upgraded -m "Reverted PyMySQL workaround"`
- **Update CHANGELOG** to note the revert and DB upgrade
- **Consider upgrading Django** at the same time if a new version is available

---

**Created:** 2025-11-03  
**Status:** ⚠️ PENDING - Waiting for flowr_prod database upgrade  
**Priority:** 🟡 Medium - Do after database upgrade, not urgent before  
**Owner:** DevOps/Backend Team

