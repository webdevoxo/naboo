# Fix: PyMySQL "not enough arguments for format string" Error

## Problem
After adding filters for archived/cancelled jobs and inactive clients, the application threw an error:
```
Error connecting to flowr_db: not enough arguments for format string
```

## Root Cause
In PyMySQL (and Python's string formatting in general), the `%` character has special meaning as a placeholder marker. When using LIKE patterns with `%` wildcards directly in SQL strings, these need to be escaped.

### The Issue in bulk_entry/views.py (Section 1):

**BROKEN CODE:**
```python
cursor.execute("""
    WHERE j.state = 1 
      AND j.creator = %s
      AND (j.status NOT LIKE '%archived%' OR j.status IS NULL)
      AND (j.status NOT LIKE '%cancel%' OR j.status IS NULL)
    ...
""", [flowr_user_id])
```

PyMySQL sees:
- 1 placeholder: `%s` (for `j.creator`)
- But also interprets `%archived%` and `%cancel%` as format strings!
- Result: It thinks there are more placeholders than arguments provided

**FIXED CODE:**
```python
cursor.execute("""
    WHERE j.state = 1 
      AND j.creator = %s
      AND (j.status NOT LIKE '%%archived%%' OR j.status IS NULL)
      AND (j.status NOT LIKE '%%cancel%%' OR j.status IS NULL)
    ...
""", [flowr_user_id])
```

By doubling the `%` to `%%`, we tell PyMySQL "this is a literal % character, not a placeholder".

## Solution Applied

### 1. **bulk_entry/views.py** (Section 1)
Changed:
- `'%archived%'` → `'%%archived%%'`
- `'%cancel%'` → `'%%cancel%%'`

### 2. **logsaver/views.py** (Section 2)
Added defensive coding:
- Check if `flowr_job_ids` is not empty before executing query
- Added debug logging to print counts
- The LIKE patterns here are passed as parameters (`query_params`), so they don't need escaping

## Why Section 2 Doesn't Need Escaping

In `logsaver/views.py`, the LIKE patterns are passed as query parameters:

```python
query_params = list(flowr_job_ids) + ['%archived%', '%cancel%']
cursor.execute("""
    WHERE j.id IN (...)
      AND (j.status LIKE %s OR j.status LIKE %s ...)
""", query_params)
```

Here the `%archived%` and `%cancel%` are Python strings passed to the `%s` placeholders. PyMySQL handles the escaping internally when it parameterizes the query.

## Testing

✅ Both files pass Python syntax validation
✅ Error should be resolved on next container restart

## Files Modified

1. `/naboo/bulk_entry/views.py` - Escaped % in LIKE patterns
2. `/naboo/logsaver/views.py` - Added defensive checks and debug logging

## Deployment

Restart the Django container to apply the fix:
```bash
docker restart naboo-app
```

Or if using docker-compose:
```bash
docker-compose -f docker-compose.prod.yml restart naboo
```

## Lesson Learned

When using PyMySQL with direct SQL queries:
- **Literal % in SQL** → Use `%%` (double percent)
- **Parameter placeholders** → Use `%s` (single percent)
- **LIKE patterns as parameters** → Pass as string to `%s`, no escaping needed

