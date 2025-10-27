# 🔒 Client Deactivation Management Command

## ✅ Command Created

A Django management command has been created to automate the client deactivation process described in `/DESACTIVATION_CLIENTS_INACTIFS.md`.

**Location:** `reporting/management/commands/deactivate_inactive_clients.py`

---

## 📝 Usage

### Preview (Dry Run)
```bash
python manage.py deactivate_inactive_clients --dry-run
```
Shows which clients would be deactivated without making any changes.

### Execute Deactivation
```bash
python manage.py deactivate_inactive_clients --execute
```
Actually deactivates the clients.

### With Backup
```bash
python manage.py deactivate_inactive_clients --execute --backup
```
Creates a backup table before deactivation (recommended for first run).

### Custom Cutoff Date
```bash
python manage.py deactivate_inactive_clients --dry-run --cutoff-date 2023-06-30
```
Use a different cutoff date (default is 2022-12-31).

---

## 🎯 What It Does

1. **Identifies** clients that:
   - Are currently active (`active = 1`)
   - Have no jobs created after the cutoff date (default: 2022-12-31)
   - Or have never created any jobs

2. **Displays** a list of clients to be deactivated with:
   - Client ID, Name, Short name
   - Total number of jobs
   - Date of last job
   - Inactivity status

3. **Creates backup** (if --backup flag is used):
   - Backup table with timestamp
   - All active clients saved before modification

4. **Deactivates** clients:
   - Sets `active = 0` in flowr_db.client table
   - Uses temporary table for safety

5. **Verifies** the operation:
   - Confirms number of deactivated clients
   - Shows remaining active/inactive counts

---

## 🔐 Safety Features

- ✅ **Dry-run by default** - won't deactivate without `--execute`
- ✅ **Backup option** - creates timestamped backup table
- ✅ **Verification** - confirms changes after execution
- ✅ **Detailed output** - shows exactly what will happen
- ✅ **Temporary table** - uses temp table for safe execution
- ✅ **Error handling** - validates dates and prevents mistakes

---

## 📊 Example Output

```
======================================================================
CLIENT DEACTIVATION PROCEDURE
======================================================================
Cutoff date: 2022-12-31
Mode: DRY RUN

STEP 1: Identifying clients to deactivate...
Found 307 clients to deactivate:

ID       Name                                     Code            Jobs     Last Job     Status              
------------------------------------------------------------------------------------------------------------------------
32       HERITAGE THE VILLAS                      HTV             34       2022-12-23   1039 days inactive  
38       SAKOA                                    SAK             16       2022-12-13   1049 days inactive  
...

🔍 DRY RUN - No changes will be made
Would deactivate 307 clients
```

---

## ⚠️ Important Notes

1. **Database**: Operations are performed on `flowr_db` (port 5507)
2. **Reversible**: You can manually update `active` back to 1 if needed
3. **No data loss**: This only changes the `active` flag, doesn't delete anything
4. **Best practice**: Always run with `--dry-run` first!

---

## 🔄 Comparison with Manual Process

| Manual SQL (from .md) | Django Command |
|----------------------|----------------|
| Multiple SQL queries | Single command |
| Manual backup creation | Automatic with `--backup` |
| Manual verification | Automatic verification |
| Copy/paste SQL | Simple command line |
| Risk of SQL errors | Validated by Django |
| ⏱️ 15 minutes | ⏱️ 2 minutes |

---

## 📞 Help

```bash
python manage.py deactivate_inactive_clients --help
```

---

**Created:** October 27, 2025  
**Based on:** DESACTIVATION_CLIENTS_INACTIFS.md  
**Status:** ✅ Tested and working

