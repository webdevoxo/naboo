# Bulk Entry: Filter Archived/Cancelled Jobs

## Overview
Updated bulk_entry Sections 1 and 2 to exclude:
- Jobs with status containing 'archived' or 'cancel' (case-insensitive)
- Jobs with status containing 'a archiver'
- Jobs with status containing 'invoiced' (but NOT 'partially invoiced')
- Jobs belonging to inactive clients (client.active = 0)

## Changes Made

### 1. Section 1: Mes Jobs (RDP/Owner)
**File**: `naboo/bulk_entry/views.py` (lines 66-87)

**What Changed**:
- Added `j.status` to SELECT clause
- Added filters to WHERE clause:
  ```sql
  AND (j.status NOT LIKE '%%archived%%' OR j.status IS NULL)
  AND (j.status NOT LIKE '%%cancel%%' OR j.status IS NULL)
  AND (j.status NOT LIKE '%%a archiver%%' OR j.status IS NULL)
  AND NOT (j.status LIKE '%%invoiced%%' AND j.status NOT LIKE '%%partially%%')
  AND (c.active = 1 OR c.active IS NULL)
  ```

**Result**: Jobs you created (as RDP/Owner) will NOT appear if they are:
- Archived
- Cancelled
- Marked as 'a archiver'
- Invoiced (but 'partially invoiced' jobs WILL appear)
- Belong to inactive clients

---

### 2. Section 2: Autres Jobs (Contributeur)
**File**: `naboo/logsaver/views.py` (lines 72-130) - `get_jobs()` function

**What Changed**:
- After fetching jobs from naboo database, the function now:
  1. Collects all `flowr_job_id` values from the result set
  2. Queries flowr_db to find which of those IDs have archived/cancelled/invoiced status OR inactive clients
  3. Excludes those jobs from the final result
  
**Query Used**:
```sql
SELECT j.id FROM job j
LEFT JOIN client c ON j.client_id = c.id
WHERE j.id IN (flowr_job_ids)
  AND (
    j.status LIKE '%archived%' 
    OR j.status LIKE '%cancel%'
    OR j.status LIKE '%a archiver%'
    OR (j.status LIKE '%invoiced%' AND j.status NOT LIKE '%partially%')
    OR c.active = 0
  )
```

**Result**: When you select a client in Section 2, the job dropdown will NOT show:
- Archived jobs
- Cancelled jobs
- Jobs marked as 'a archiver'
- Invoiced jobs (but 'partially invoiced' jobs WILL appear)
- Jobs belonging to inactive clients

---

## Filter Logic

### Jobs Excluded:
- ✅ `job.state = 0` (inactive job)
- ✅ `job.status` contains 'archived' (e.g., 'archived', 'Archived', 'ARCHIVED')
- ✅ `job.status` contains 'cancel' (e.g., 'cancel', 'cancelled', 'Cancelled', 'CANCELED')
- ✅ `job.status` contains 'a archiver' **NEW**
- ✅ `job.status` contains 'invoiced' BUT NOT 'partially' (excludes fully invoiced jobs) **NEW**
- ✅ `client.active = 0` (inactive client)

### Jobs Included:
- ✅ `job.state = 1` (active job)
- ✅ `job.status IS NULL` (no status set)
- ✅ `job.status` = 'partially invoiced' (explicitly allowed) **NEW**
- ✅ `job.status` with any other value (e.g., 'active', 'pending', etc.)
- ✅ `client.active = 1` (active client) or `client.active IS NULL`

### Special Case: Invoiced Jobs
The filter logic for 'invoiced' is designed to:
- ❌ **EXCLUDE**: 'invoiced', 'Invoiced', 'INVOICED', 'fully invoiced'
- ✅ **INCLUDE**: 'partially invoiced', 'Partially Invoiced'

This is achieved with: `(status LIKE '%invoiced%' AND status NOT LIKE '%partially%')`

---

## Database Tables

### flowr_db.job columns used:
- `id` (flowr_job_id)
- `state` (1 = active, 0 = inactive)
- `status` (text field, can contain 'archived', 'cancelled', etc.)
- `creator` (user who created the job)
- `client_id` (foreign key to flowr_db.client)

### flowr_db.client columns used:
- `id` (client_id)
- `name` (client name)
- `active` (1 = active, 0 = inactive) **NEW**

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

3. **NULL Safe**: 
   - `OR j.status IS NULL` ensures jobs without a status are still included
   - `OR c.active IS NULL` ensures jobs without client info are still included (shouldn't happen with proper foreign keys)

4. **Client Active Filter**: 
   - Section 1: `AND (c.active = 1 OR c.active IS NULL)` - only show jobs from active clients
   - Section 2: `OR c.active = 0` - exclude jobs from inactive clients

5. **PyMySQL Direct Connection**: Both implementations use direct PyMySQL connections to bypass Django's MariaDB 10.5+ version requirement

6. **Error Handling**: Section 2 includes try/except to gracefully handle flowr_db connection errors

---

## Testing Checklist

### Section 1: Mes Jobs (RDP/Owner)
- [ ] Verify archived jobs DON'T appear
- [ ] Verify cancelled jobs DON'T appear
- [ ] Verify jobs marked 'a archiver' DON'T appear **NEW**
- [ ] Verify 'invoiced' jobs DON'T appear **NEW**
- [ ] Verify 'partially invoiced' jobs DO appear **NEW**
- [ ] Verify jobs with inactive clients DON'T appear
- [ ] Verify active jobs with active clients DO appear

### Section 2: Autres Jobs (Contributeur)
- [ ] Select a client with archived jobs, verify they DON'T appear
- [ ] Select a client with cancelled jobs, verify they DON'T appear
- [ ] Select a client with 'a archiver' jobs, verify they DON'T appear **NEW**
- [ ] Select a client with 'invoiced' jobs, verify they DON'T appear **NEW**
- [ ] Select a client with 'partially invoiced' jobs, verify they DO appear **NEW**
- [ ] Select an active client, verify their jobs DO appear
- [ ] Verify jobs from inactive clients DON'T appear in dropdown

### Section 3: Tâches Administratives
- [ ] (unchanged) Administrative tasks still work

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

