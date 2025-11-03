# 🚀 Deployment Checklist - PyMySQL Direct Connections

## Files to Deploy (6 Python files)

```bash
# From local machine to server
scp bulk_entry/views.py evolution@naboo:/var/www/naboo2/naboo/bulk_entry/
scp logsaver/views.py evolution@naboo:/var/www/naboo2/naboo/logsaver/
scp reporting/models.py evolution@naboo:/var/www/naboo2/naboo/reporting/
scp reporting/management/commands/deactivate_inactive_clients.py evolution@naboo:/var/www/naboo2/naboo/reporting/management/commands/
scp job_relations/management/commands/test_cross_database.py evolution@naboo:/var/www/naboo2/naboo/job_relations/management/commands/
scp job_relations/management/commands/create_flowr_user_mappings.py evolution@naboo:/var/www/naboo2/naboo/job_relations/management/commands/

# Or using git (recommended):
git add bulk_entry/views.py
git add logsaver/views.py
git add reporting/models.py
git add reporting/management/commands/deactivate_inactive_clients.py
git add job_relations/management/commands/test_cross_database.py
git add job_relations/management/commands/create_flowr_user_mappings.py
git add PYMYSQL_DIRECT_CONNECTION_MIGRATION.md
git add DEPLOY_CHECKLIST.md
git commit -m "fix: Replace all connections['flowr_db'] with direct PyMySQL for MariaDB 10.0.22 compatibility"
git push
```

## On Server

```bash
ssh evolution@naboo
cd /var/www/naboo2

# If using git:
git pull

# Restart Docker container
sudo docker-compose -f docker-compose.prod.yml restart naboo

# Wait 5 seconds
sleep 5

# Check logs
sudo docker logs naboo-app --tail 50
```

## ✅ Verification Tests

### 1. Test Management Commands

```bash
# Test cross-database connectivity
sudo docker exec naboo-app python manage.py test_cross_database

# Test user mappings (dry-run)
sudo docker exec naboo-app python manage.py create_user_mappings --dry-run

# Test flowr user mappings (dry-run)
sudo docker exec naboo-app python manage.py create_flowr_user_mappings --dry-run

# Test inactive clients command (dry-run)
sudo docker exec naboo-app python manage.py deactivate_inactive_clients --dry-run
```

### 2. Test Web Endpoints

Open in browser:
- ✅ http://nabooclient.andco.lan/bulk/
- ✅ http://nabooclient.andco.lan/savelogs/
- ✅ http://nabooclient.andco.lan/admin/job_relations/jobrelation/

Each should:
- Load without `NotSupportedError`
- Show active jobs from flowr_db
- Allow creating time entries

### 3. Test From Command Line

```bash
# Test bulk entry page
curl -I http://10.9.152.58:9120/bulk/

# Should return: HTTP/1.1 302 Found (redirect to login)
# Or HTTP/1.1 200 OK (if already logged in)
```

## 🎯 Expected Results

### ✅ Success Indicators:
- Docker container starts without errors
- No `NotSupportedError: MariaDB 10.5 or later is required`
- `/bulk/` page loads and shows jobs
- `/savelogs/` page loads and shows jobs
- Admin job relations page works
- All management commands execute without errors

### ❌ If Errors Occur:

1. **Check Docker logs:**
   ```bash
   sudo docker logs naboo-app --tail 100
   ```

2. **Check environment variables:**
   ```bash
   sudo docker exec naboo-app env | grep -E "(FLOWR|DB_)"
   ```

3. **Test database connectivity manually:**
   ```bash
   sudo docker exec naboo-app python manage.py shell
   ```
   ```python
   import os
   import pymysql
   
   # Test flowr_db connection
   conn = pymysql.connect(
       host=os.environ['FLOWR_DB_HOST'],
       port=int(os.environ['FLOWR_DB_PORT']),
       user=os.environ['FLOWR_DB_USER'],
       password=os.environ['FLOWR_DB_PASSWORD'],
       database=os.environ['FLOWR_DB_NAME']
   )
   cursor = conn.cursor()
   cursor.execute("SELECT DATABASE(), VERSION()")
   print(cursor.fetchone())
   cursor.close()
   conn.close()
   ```

4. **Check MySQL grants on flowr_prod server:**
   ```sql
   -- On flowr_prod MySQL server:
   SHOW GRANTS FOR 'flowr_prod_mysql'@'%';
   ```

## 📋 Environment Variables Checklist

Ensure `.env` on server has:
```bash
# Naboo database (local MariaDB 10.11 container)
DB_HOST=db
DB_PORT=3306
DB_USER=naboo_user
DB_PASSWORD=your_password
DB_NAME=naboo

# Flowr database (remote MariaDB 10.0.22)
FLOWR_DB_HOST=10.9.151.51
FLOWR_DB_PORT=3306
FLOWR_DB_USER=flowr_prod_mysql
FLOWR_DB_PASSWORD=your_flowr_password
FLOWR_DB_NAME=flowr_prod
```

## 🎉 Completion

Once all tests pass, the migration is complete!

**What Changed:**
- ALL `connections['flowr_db']` replaced with direct PyMySQL connections
- Application now works with MariaDB 10.0.22 (flowr_prod)
- Environment variables properly used for flowr_db host/credentials
- Connection management is explicit (open/close)

**What Works Now:**
- ✅ Bulk time entry interface
- ✅ Logsaver/Jobtimer interface
- ✅ Job relations admin
- ✅ All cross-database management commands
- ✅ User mapping functionality

Date: 2025-11-03

