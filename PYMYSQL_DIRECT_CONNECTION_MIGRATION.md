# PyMySQL Direct Connection Migration

## 🎯 Purpose
Replaced **ALL** Django `connections['flowr_db']` usage with **direct PyMySQL connections** to bypass Django's MariaDB 10.5+ version requirement. This allows the application to work with the legacy MariaDB 10.0.22 flowr_prod database.

## 📊 Summary

### Files Modified: **6 Python files**

1. ✅ `bulk_entry/views.py`
2. ✅ `logsaver/views.py`
3. ✅ `reporting/models.py`
4. ✅ `reporting/management/commands/deactivate_inactive_clients.py`
5. ✅ `job_relations/management/commands/test_cross_database.py`
6. ✅ `job_relations/management/commands/create_flowr_user_mappings.py`

### Total Replacements: **13 instances**

## 🔧 Changes Made

### Pattern Used Everywhere:

**OLD (Django ORM - fails with MariaDB 10.0.22):**
```python
from django.db import connections

with connections['flowr_db'].cursor() as cursor:
    cursor.execute("SELECT ...")
    results = cursor.fetchall()
```

**NEW (Direct PyMySQL - works with any MariaDB/MySQL):**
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

flowr_conn = get_flowr_connection()
cursor = flowr_conn.cursor()
cursor.execute("SELECT ...")
results = cursor.fetchall()
cursor.close()
flowr_conn.close()
```

## 📝 Detailed File Changes

### 1. `bulk_entry/views.py`
- **Instances:** 1
- **Location:** `index()` view - fetching active jobs for user
- **Change:** Direct PyMySQL connection in try/except block

### 2. `logsaver/views.py`
- **Instances:** 1
- **Location:** `jobtimer()` view - fetching active jobs for user
- **Change:** Direct PyMySQL connection in try/except block

### 3. `reporting/models.py`
- **Instances:** 2
- **Methods Updated:**
  - `Jobs.get_flowr_job_data()` - fetching flowr job details
  - `Jobs.get_flowr_creator_info()` - fetching flowr user info
- **Change:** Both methods now use direct PyMySQL connections

### 4. `reporting/management/commands/deactivate_inactive_clients.py`
- **Instances:** 4
- **Added:** `get_flowr_connection()` helper method
- **Locations:**
  1. STEP 1: Identifying clients to deactivate
  2. STEP 2: Creating backup table
  3. STEP 3: Deactivating clients (with temp table)
  4. STEP 4: Verification queries

### 5. `job_relations/management/commands/test_cross_database.py`
- **Instances:** 3
- **Added:** `get_flowr_connection()` helper method
- **Locations:**
  1. Test flowr_db connection
  2. Check job table existence and count
  3. Check users table existence and count

### 6. `job_relations/management/commands/create_flowr_user_mappings.py`
- **Instances:** 1
- **Added:** `get_flowr_connection()` helper method
- **Location:** Fetching flowr_db users for mapping

## 🌟 Benefits

1. **✅ Compatible with MariaDB 10.0.22** - No more `NotSupportedError`
2. **✅ Uses Environment Variables** - Properly uses `FLOWR_DB_HOST`, `FLOWR_DB_PORT`, etc.
3. **✅ Fallback Support** - Falls back to `DB_HOST` if `FLOWR_DB_HOST` not set
4. **✅ Proper Connection Management** - Explicit `cursor.close()` and `flowr_conn.close()`
5. **✅ Error Handling** - All wrapped in try/except blocks
6. **✅ Consistent Pattern** - Same approach used everywhere

## 🚀 Testing

All endpoints should now work:

```bash
# Web interfaces:
http://nabooclient.andco.lan/bulk/
http://nabooclient.andco.lan/savelogs/
http://nabooclient.andco.lan/admin/job_relations/jobrelation/

# Management commands:
python manage.py test_cross_database
python manage.py create_user_mappings --dry-run
python manage.py create_flowr_user_mappings --dry-run
python manage.py deactivate_inactive_clients --dry-run
```

## 📋 Environment Variables Required

```bash
# .env file must have:
FLOWR_DB_HOST=10.9.151.51
FLOWR_DB_PORT=3306
FLOWR_DB_USER=flowr_prod_mysql
FLOWR_DB_PASSWORD=your_password
FLOWR_DB_NAME=flowr_prod
```

## ⚠️ Important Notes

1. **Django `connections['flowr_db']` is NO LONGER USED** for actual queries
2. **FlowrJob admin is DISABLED** - commented out in `job_relations/admin.py`
3. **All flowr_db access now bypasses Django ORM** - uses raw PyMySQL
4. **Connection pooling is NOT used** - each query opens/closes connection (acceptable for low-frequency cross-DB queries)

## 🎉 Status

**ALL DONE!** Every single usage of `connections['flowr_db']` in Python code has been replaced with direct PyMySQL connections.

Date: 2025-11-03

