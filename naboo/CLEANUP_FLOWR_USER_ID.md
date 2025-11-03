# Cleanup: Removed `flowr_user_id` from Jobs Table

**Date:** November 3, 2025  
**Reason:** The `flowr_user_id` column was defined in the `Jobs` model but doesn't exist in the actual database table, causing runtime errors.

## ✅ What Was Done

### 1. Fixed the `Jobs` Model
**File:** `naboo/reporting/models.py`

- ❌ **Removed:** `flowr_user_id = models.IntegerField(...)` field
- ✅ **Kept:** `flowr_job_id = models.IntegerField(...)` field (used for mapping)

The Jobs model now correctly reflects the actual database schema.

### 2. Deleted Unused Management Commands

The following commands tried to read/write the non-existent `flowr_user_id` column:

- ❌ **Deleted:** `user_mapping/management/commands/update_jobs_mappings.py`
- ❌ **Deleted:** `user_mapping/management/commands/revert_jobs_mapping.py`
- ❌ **Deleted:** `sync_flowr_jobs.py`

### 3. Updated Documentation

Updated the following files to remove references to deleted commands and the non-existent column:

- ✅ `user_mapping/README.md`
- ✅ `user_mapping/QUICK_START.md`

## 🎯 How It Works Now

### Cross-Database Access Pattern

The application **does NOT** store `flowr_user_id` in the `Jobs` table. Instead:

1. **User logs in** → Django User
2. **Look up mapping** → `UserMapping.flowr_user_id` (stored in `user_mapping` table)
3. **Query flowr_db directly** → Fetch jobs where `job.creator = flowr_user_id`

```python
# Example: bulk_entry/views.py
user_mapping = UserMapping.objects.get(user=request.user)
flowr_user_id = user_mapping.flowr_user_id

# Query flowr_db directly
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("""
        SELECT j.id, j.job_number, j.name
        FROM job j
        WHERE j.creator = %s AND j.state = 1
    """, [flowr_user_id])
    my_jobs = cursor.fetchall()
```

## 📊 Database Schema

### `user_mapping` table
```sql
CREATE TABLE user_mapping (
    id INT PRIMARY KEY AUTO_INCREMENT,
    django_user_id INT NOT NULL,
    flowr_user_id INT NOT NULL,      -- ✅ Stored here
    flowr_username VARCHAR(255),
    FOREIGN KEY (django_user_id) REFERENCES auth_user(id)
);
```

### `Jobs` table
```sql
-- naboo_staging database
CREATE TABLE Jobs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    ...
    flowr_job_id INT NULL,           -- ✅ For mapping to flowr job.id
    -- flowr_user_id NOT HERE       -- ❌ Removed from model
    ...
);
```

### `job` table (flowr_db)
```sql
-- flowr_db database (remote)
CREATE TABLE job (
    id INT PRIMARY KEY,
    job_number VARCHAR(255),
    name VARCHAR(255),
    creator INT,                     -- ✅ Creator is stored here
    state INT,                       -- 1 = active, 0 = inactive
    ...
);
```

## 🛠️ Available Commands

### Create User Mappings
```bash
# Preview
python manage.py create_user_mappings --sql-file users.sql --dry-run

# Execute
python manage.py create_user_mappings --sql-file users.sql
```

### Revert User Mappings
```bash
# Delete all mappings
python manage.py revert_user_mapping --no-confirm
```

## ✅ Verification

```bash
python manage.py shell
```

```python
from user_mapping.models import UserMapping
from django.db import connections

# Check mappings
print(f"Total mappings: {UserMapping.objects.count()}")

# Test cross-database access
mapping = UserMapping.objects.first()
if mapping:
    print(f"\nUser: {mapping.user.username}")
    print(f"Flowr User ID: {mapping.flowr_user_id}")
    
    # Get their jobs from flowr_db
    with connections['flowr_db'].cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) 
            FROM job 
            WHERE creator = %s AND state = 1
        """, [mapping.flowr_user_id])
        count = cursor.fetchone()[0]
        print(f"Active jobs in flowr: {count}")
```

## 🎉 Benefits

1. **No More Errors:** Fixed `OperationalError: Unknown column 'Jobs.flowr_user_id'`
2. **Simpler Codebase:** Removed 200+ lines of unused code
3. **Accurate Documentation:** Updated guides reflect actual implementation
4. **Single Source of Truth:** Creator info stays in flowr_db where it belongs
5. **Easier Maintenance:** Fewer commands to maintain

## 📝 Notes

- The `Jobs` table still has `flowr_job_id` for optional mapping
- All job queries go directly to `flowr_db` (cross-database)
- `UserMapping` is the only table linking Django users to flowr users
- No database migrations needed (column never existed in production)

