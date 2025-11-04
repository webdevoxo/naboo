# Bulk Entry: Filter Archived/Cancelled Jobs

## Overview
Updated bulk_entry Sections 1 and 2 to exclude jobs with status containing 'archived' or 'cancel' (case-insensitive).

## Changes Made

### 1. Section 1: Mes Jobs (RDP/Owner)
**File**: `naboo/bulk_entry/views.py` (lines 66-84)

**What Changed**:
- Added `j.status` to SELECT clause
- Added status filters to WHERE clause:
  ```sql
  AND (j.status NOT LIKE '%archived%' OR j.status IS NULL)
  AND (j.status NOT LIKE '%cancel%' OR j.status IS NULL)
  ```

**Result**: Jobs you created (as RDP/Owner) that are archived or cancelled will NOT appear in Section 1.

---

### 2. Section 2: Autres Jobs (Contributeur)
**File**: `naboo/logsaver/views.py` (lines 72-125) - `get_jobs()` function

**What Changed**:
- After fetching jobs from naboo database, the function now:
  1. Collects all `flowr_job_id` values from the result set
  2. Queries flowr_db to find which of those IDs have archived/cancelled status
  3. Excludes those jobs from the final result
  
**Query Used**:
```sql
SELECT id FROM job 
WHERE id IN (flowr_job_ids)
  AND (status LIKE '%archived%' OR status LIKE '%cancel%')
```

**Result**: When you select a client in Section 2, the job dropdown will NOT show archived or cancelled jobs.

---

## Filter Logic

### Jobs Excluded:
- ✅ `state = 0` (inactive, existing filter)
- ✅ `status` contains 'archived' (e.g., 'archived', 'Archived', 'ARCHIVED')
- ✅ `status` contains 'cancel' (e.g., 'cancel', 'cancelled', 'Cancelled', 'CANCELED')

### Jobs Included:
- ✅ `state = 1` (active)
- ✅ `status IS NULL` (no status set)
- ✅ `status` with any other value (e.g., 'active', 'pending', etc.)

---

## Database Tables

### flowr_db.job columns used:
- `id` (flowr_job_id)
- `state` (1 = active, 0 = inactive)
- `status` (text field, can contain 'archived', 'cancelled', etc.)
- `creator` (user who created the job)

### naboo.Jobs columns used:
- `flowr_job_id` (references flowr_db.job.id)
- `active` (boolean)
- `client`, `project`, `number`, `title`

---

## Technical Notes

1. **Case-Insensitive**: The LIKE operator matches case-insensitively in MySQL/MariaDB
2. **Partial Match**: `LIKE '%archived%'` matches:
   - "archived"
   - "Archived by admin"
   - "pre-archived"
   - Any string containing "archived"

3. **NULL Safe**: The `OR j.status IS NULL` ensures jobs without a status are still included

4. **PyMySQL Direct Connection**: Both implementations use direct PyMySQL connections to bypass Django's MariaDB 10.5+ version requirement

5. **Error Handling**: Section 2 includes try/except to gracefully handle flowr_db connection errors

---

## Testing Checklist

- [ ] Section 1: Verify archived jobs DON'T appear in "Mes Jobs"
- [ ] Section 1: Verify cancelled jobs DON'T appear in "Mes Jobs"
- [ ] Section 1: Verify active jobs DO appear in "Mes Jobs"
- [ ] Section 2: Select a client with archived jobs, verify they DON'T appear
- [ ] Section 2: Select a client with cancelled jobs, verify they DON'T appear
- [ ] Section 2: Verify active jobs DO appear in dropdown
- [ ] Section 3: (unchanged) Administrative tasks still work

---

## Files Modified

1. `/naboo/bulk_entry/views.py` - Section 1 query filter
2. `/naboo/logsaver/views.py` - Section 2 `get_jobs()` function

Both files passed syntax validation ✅

---

## Deployment Notes

No database schema changes required. This is a pure query filter change.

Simply restart the Django application (uWSGI/Docker container) to apply:
```bash
docker restart naboo-app
```

