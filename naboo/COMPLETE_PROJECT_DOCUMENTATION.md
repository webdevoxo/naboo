# NABOO - Complete Project Documentation

**Project**: Time Tracking & Job Management System  
**Version**: 2.0  
**Date**: November 2025  
**Stack**: Django 5.2 + MySQL/MariaDB + Docker + uWSGI + Nginx

---

## 📑 Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Database Schema](#database-schema)
4. [Installation & Setup](#installation--setup)
5. [Features & Apps](#features--apps)
6. [Deployment](#deployment)
7. [Management Commands](#management-commands)
8. [Troubleshooting](#troubleshooting)
9. [API & Workflows](#api--workflows)

---

## 1. Project Overview

### What is NABOO?

NABOO is a time tracking and job management system that bridges two databases:
- **Local Django database** (`naboo_staging`) - User management, time logs
- **Remote Flowr database** (`flowr_db`) - External job management system

### Key Features

- ✅ **Bulk Time Entry Interface** - Enter multiple time entries at once
- ✅ **Cross-Database Job Access** - Query jobs from external Flowr system
- ✅ **User Mapping** - Link Django users to Flowr users
- ✅ **Cost Categories** - Dynamic cost categories per job
- ✅ **Admin Interface** - Django admin for management
- ✅ **Reporting** - Time logs and job reports
- ✅ **Docker Deployment** - Production-ready containerization

### Tech Stack

```yaml
Backend:
  - Django: 5.2.6
  - Python: 3.13
  - Database: MySQL/MariaDB 10.11
  - Auth: LDAP/Django Auth

Frontend:
  - JavaScript (ES6)
  - Moment.js (date handling)
  - jQuery (Ajax requests)

Deployment:
  - Docker + Docker Compose
  - uWSGI (application server)
  - Nginx (reverse proxy)
  - python-dotenv (environment variables)

Dependencies:
  - PyMySQL: Database connector
  - django-auth-ldap: LDAP authentication
  - python-dotenv: Environment configuration
```

---

## 2. Architecture

### 2.1 Database Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         NABOO SYSTEM                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────┐         ┌─────────────────────┐      │
│  │  naboo_staging DB   │         │    flowr_db DB      │      │
│  │   (localhost:3307)  │         │  (remote server)    │      │
│  │                     │         │                     │      │
│  │  ┌───────────────┐  │         │  ┌───────────────┐  │      │
│  │  │ auth_user     │  │         │  │ users         │  │      │
│  │  │ - id          │  │         │  │ - id          │  │      │
│  │  │ - username    │  │         │  │ - username    │  │      │
│  │  └───────────────┘  │         │  └───────────────┘  │      │
│  │         ▲            │         │         ▲           │      │
│  │         │            │         │         │           │      │
│  │         │            │         │         │           │      │
│  │  ┌──────┴────────┐  │         │  ┌──────┴────────┐  │      │
│  │  │ user_mapping  │  │  MAPS   │  │               │  │      │
│  │  │ - django_user ├──┼─────────┼──► flowr_user_id│  │      │
│  │  │ - flowr_user_id│ │         │  │               │  │      │
│  │  │ - flowr_username│ │         │  │               │  │      │
│  │  └───────────────┘  │         │  └───────────────┘  │      │
│  │                     │         │                     │      │
│  │  ┌───────────────┐  │         │  ┌───────────────┐  │      │
│  │  │ Jobs          │  │ CROSS   │  │ job           │  │      │
│  │  │ - id          │  │ DATABASE│  │ - id          │  │      │
│  │  │ - flowr_job_id├──┼─────────┼──► (job.id)     │  │      │
│  │  │ - client      │  │  QUERY  │  │ - job_number  │  │      │
│  │  │ - project     │  │         │  │ - name        │  │      │
│  │  │ - number      │  │         │  │ - creator     │  │      │
│  │  └───────────────┘  │         │  │ - state       │  │      │
│  │                     │         │  └───────────────┘  │      │
│  │  ┌───────────────┐  │         │                     │      │
│  │  │ Joblogs       │  │         │  ┌───────────────┐  │      │
│  │  │ - idx (PK)    │  │         │  │ client        │  │      │
│  │  │ - user        │  │         │  │ - id          │  │      │
│  │  │ - job_number  │  │         │  │ - name        │  │      │
│  │  │ - start       │  │         │  │ - active      │  │      │
│  │  │ - end_date    │  │         │  └───────────────┘  │      │
│  │  │ - bt (time)   │  │         │                     │      │
│  │  │ - comment     │  │         │  ┌───────────────┐  │      │
│  │  └───────────────┘  │         │  │ project       │  │      │
│  │                     │         │  │ - id          │  │      │
│  └─────────────────────┘         │  │ - name        │  │      │
│                                   │  │ - active      │  │      │
│                                   │  └───────────────┘  │      │
│                                   └─────────────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Application Structure

```
naboo/
├── manage.py
├── naboo/                      # Main Django project
│   ├── settings.py             # Central configuration (uses .env)
│   ├── urls.py                 # URL routing
│   └── wsgi.py                 # WSGI entry point
│
├── reporting/                  # Time tracking & reporting
│   ├── models.py               # Jobs, Joblogs, Clients, etc.
│   ├── views.py                # Reporting views
│   ├── forms.py                # Dynamic forms (lazy-loaded)
│   └── admin.py                # Admin interface
│
├── bulk_entry/                 # Bulk time entry interface
│   ├── models.py               # (empty - uses reporting models)
│   ├── views.py                # Bulk entry logic
│   ├── templates/
│   │   └── bulk_entry/
│   │       └── index.html      # Main bulk entry UI
│   └── README.md               # Feature documentation
│
├── user_mapping/               # Django ↔ Flowr user mapping
│   ├── models.py               # UserMapping model
│   ├── admin.py                # Admin interface
│   ├── management/commands/
│   │   ├── create_user_mappings.py  # Create mappings from SQL
│   │   └── revert_user_mapping.py   # Delete mappings
│   ├── README.md               # Complete documentation
│   └── QUICK_START.md          # Quick start guide
│
├── logsaver/                   # Individual time entry
│   ├── models.py               # (uses reporting models)
│   ├── views.py                # Time entry logic
│   ├── templates/              # Time entry UI
│   └── static/                 # JavaScript for UI
│
├── compilation/                # Data compilation
│   ├── models.py               # Compilation models
│   └── views.py                # Compilation logic
│
├── holiday_log/                # Holiday tracking
├── compare_logs/               # Log comparison tools
├── docs/                       # Documentation app
└── migration/                  # Legacy migration app

Root Level:
├── Dockerfile                  # Docker build config
├── docker-compose.prod.yml     # Production compose file
├── uwsgi.ini                   # uWSGI configuration
├── nginx.conf                  # Nginx configuration
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variables template
└── COMPLETE_PROJECT_DOCUMENTATION.md  # This file
```

### 2.3 Data Flow - Bulk Entry

```
1. User Login
   └─> Django Authentication
       └─> Check UserMapping for flowr_user_id

2. Load Bulk Entry Page
   └─> GET /bulk/
       ├─> Query naboo_staging for:
       │   ├─> Depts (departments)
       │   ├─> Clients (active clients)
       │   └─> CostCats (cost categories)
       │
       └─> Query flowr_db for user's jobs:
           SELECT j.id, j.job_number, j.name, c.name, p.name
           FROM job j
           LEFT JOIN client c ON j.client_id = c.id
           LEFT JOIN project p ON j.project_id = p.id
           WHERE j.state = 1 AND j.creator = %s
           (flowr_user_id from UserMapping)

3. User Enters Time
   └─> JavaScript builds JSON:
       {
         "start_date": "2025-11-03",
         "end_date": "2025-11-03",
         "section1_lines": [
           {
             "job_number": "12345",
             "client": "ClientX",
             "project": "ProjectY",
             "title": "Job Title",
             "time": "02:30",
             "costcat": "DEV",
             "comment": "Work done",
             "flowr_job_id": 123
           }
         ],
         "section2_lines": [...],
         "section3_lines": [...]
       }

4. Submit Time Entries
   └─> POST /bulk/save/
       └─> For each entry:
           ├─> Generate unique idx (MD5 hash)
           ├─> Create Joblogs record
           │   ├─> user = request.user.username
           │   ├─> deptid = user's department
           │   ├─> start/end_date from JSON
           │   ├─> bt (billable time)
           │   ├─> comment
           │   └─> flowr_job_id (optional)
           └─> Return success/error JSON

5. Success
   └─> Display confirmation
   └─> Clear form (optional)
```

---

## 3. Database Schema

### 3.1 naboo_staging Tables

#### user_mapping
```sql
CREATE TABLE user_mapping (
    id INT PRIMARY KEY AUTO_INCREMENT,
    django_user_id INT NOT NULL UNIQUE,
    flowr_user_id INT NOT NULL,
    flowr_username VARCHAR(255),
    FOREIGN KEY (django_user_id) REFERENCES auth_user(id),
    INDEX idx_flowr_user_id (flowr_user_id)
);
```

#### Jobs
```sql
CREATE TABLE Jobs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    idx VARCHAR(200),
    deptid TEXT,
    CLIENT TEXT,
    PROJECT TEXT,
    NUMBER VARCHAR(255),
    TITLE TEXT,
    SENT VARCHAR(1) DEFAULT '0',
    active TINYINT(1) DEFAULT 1,
    code_affaire VARCHAR(255),
    est_time TEXT,
    job_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    quote_issuer VARCHAR(255),
    billable TINYINT(1) DEFAULT 1,
    flowr_job_id INT,
    INDEX idx_number (NUMBER),
    INDEX idx_flowr_job_id (flowr_job_id)
);
```

#### Joblogs
```sql
CREATE TABLE Joblogs (
    idx VARCHAR(200) PRIMARY KEY,
    deptid INT,
    costcat TEXT,
    client TEXT,
    project TEXT,
    number VARCHAR(255),
    description TEXT,
    user VARCHAR(255),
    start DATETIME,
    end_date DATETIME,
    bt VARCHAR(10),  -- Billable time (HH:MM)
    comment TEXT,
    flowr_job_id INT,
    INDEX idx_user (user),
    INDEX idx_date (start)
);
```

### 3.2 flowr_db Tables (Read-Only)

#### job
```sql
CREATE TABLE job (
    id INT PRIMARY KEY,
    job_number VARCHAR(255),
    name VARCHAR(255),
    creator INT,         -- Links to users.id
    client_id INT,
    project_id INT,
    state INT,           -- 1 = active, 0 = inactive
    status INT,
    created DATETIME,
    modified DATETIME,
    INDEX idx_creator (creator),
    INDEX idx_state (state)
);
```

#### users
```sql
CREATE TABLE users (
    id INT PRIMARY KEY,
    username VARCHAR(255),
    email VARCHAR(255),
    first_name VARCHAR(255),
    last_name VARCHAR(255)
);
```

---

## 4. Installation & Setup

### 4.1 Local Development Setup

#### Prerequisites
```bash
# Install Python 3.13+
brew install python@3.13  # macOS
# or
sudo apt install python3.13  # Ubuntu

# Install MySQL/MariaDB
brew install mysql  # macOS
# or
sudo apt install mariadb-server  # Ubuntu
```

#### Setup Steps

```bash
# 1. Clone repository
cd /path/to/workspace
git clone <repo-url> Naboo
cd Naboo

# 2. Create virtual environment
python3.13 -m venv env
source env/bin/activate  # macOS/Linux
# or
env\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env file
cp .env.example .env
# Edit .env with your database credentials

# 5. Run migrations
cd naboo
python manage.py migrate

# 6. Create superuser
python manage.py createsuperuser

# 7. Create user mappings (optional)
python manage.py create_user_mappings --sql-file path/to/users.sql

# 8. Run development server
python manage.py runserver
# Visit http://localhost:8000
```

#### Environment Variables (.env)

```bash
# Django Settings
DJANGO_SECRET_KEY=your-secret-key-here
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:8000

# Database - naboo (default)
DB_ENGINE=django.db.backends.mysql
DB_NAME=naboo_staging
DB_HOST=localhost
DB_PORT=3307
DB_USER=root
DB_PASSWORD=your_password

# Database - flowr_db (remote)
FLOWR_DB_NAME=flowr_prod
FLOWR_DB_USER=flowr_user
FLOWR_DB_PASSWORD=flowr_password

# Optional: Database root password (for Docker)
DB_ROOT_PASSWORD=root_password
```

---

## 5. Features & Apps

### 5.1 Bulk Entry Interface

**URL**: `/bulk/`  
**Purpose**: Enter multiple time entries at once  
**File**: `bulk_entry/views.py`

#### Features
- ✅ **Section 1**: My Jobs (RDP/Owner) - Jobs where user is creator
- ✅ **Section 2**: Other Jobs (Contributor) - Jobs from other users
- ✅ **Section 3**: Admin Time - Non-job time entries
- ✅ **Dynamic Cost Categories**: Loaded per job from flowr_db
- ✅ **Date Range**: Start and end date selection
- ✅ **Time Format**: HH:MM (e.g., 02:30)
- ✅ **Comments**: Optional per entry
- ✅ **Validation**: Client-side and server-side

#### Workflow
1. User selects date range
2. Section 1 auto-populates with user's active jobs from flowr_db
3. User can add rows in Section 2 for other jobs
4. User can add rows in Section 3 for admin time
5. User enters time and comments
6. Click "Save All" to submit
7. Server creates Joblogs entries

#### Technical Details

**Query for My Jobs:**
```sql
SELECT
    j.id as flowr_job_id,
    j.job_number,
    j.name as title,
    c.name as client,
    p.name as project,
    j.creator,
    j.state
FROM job j
LEFT JOIN client c ON j.client_id = c.id
LEFT JOIN project p ON j.project_id = p.id
WHERE j.state = 1
  AND j.creator = %s
ORDER BY c.name, j.job_number
```

**Save Endpoint**: `POST /bulk/save/`

```python
{
    "start_date": "2025-11-03",
    "end_date": "2025-11-03",
    "section1_lines": [
        {
            "job_number": "12345",
            "client": "ClientX",
            "project": "ProjectY",
            "title": "Job Title",
            "time": "02:30",
            "costcat": "DEV",
            "comment": "Development work",
            "flowr_job_id": 123
        }
    ],
    "section2_lines": [],
    "section3_lines": []
}
```

**Response**:
```json
{
    "success": true,
    "saved_count": 5,
    "errors": []
}
```

---

### 5.2 User Mapping

**Purpose**: Link Django users to Flowr users  
**App**: `user_mapping`

#### Features
- ✅ One-to-one mapping between Django User and Flowr User
- ✅ Management commands for batch creation
- ✅ Admin interface for viewing/editing
- ✅ Dry-run mode for testing
- ✅ Reversible operations

#### Management Commands

**Create Mappings:**
```bash
# Preview
python manage.py create_user_mappings --sql-file users.sql --dry-run

# Execute
python manage.py create_user_mappings --sql-file users.sql
```

**Revert Mappings:**
```bash
# With confirmation
python manage.py revert_user_mapping

# Without confirmation
python manage.py revert_user_mapping --no-confirm
```

#### SQL File Format (users.sql)
```sql
INSERT INTO users VALUES (1, 'john.doe', 'john@example.com', ...);
INSERT INTO users VALUES (2, 'jane.smith', 'jane@example.com', ...);
```

#### Verification
```python
from user_mapping.models import UserMapping
from django.db import connections

# Check mappings
print(f"Total mappings: {UserMapping.objects.count()}")

# Test cross-database access
mapping = UserMapping.objects.first()
if mapping:
    with connections['flowr_db'].cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) FROM job 
            WHERE creator = %s AND state = 1
        """, [mapping.flowr_user_id])
        print(f"Active jobs: {cursor.fetchone()[0]}")
```

---

### 5.3 Client Deactivation

**Purpose**: Automatically deactivate inactive clients  
**Command**: `deactivate_inactive_clients`

#### Features
- ✅ Finds clients with no jobs in X months
- ✅ Marks them as inactive
- ✅ Dry-run mode
- ✅ Automatic SQL backup before changes

#### Usage
```bash
# Preview (dry-run)
python manage.py deactivate_inactive_clients --months 6 --dry-run

# Execute with backup
python manage.py deactivate_inactive_clients --months 6

# Skip backup
python manage.py deactivate_inactive_clients --months 6 --no-backup
```

---

## 6. Deployment

### 6.1 Docker Production Setup

#### Architecture
```
Host Server (Ubuntu)
├── Nginx (port 9120)           # Reverse proxy
│   └─> Docker Container
│       └── uWSGI (port 8000)   # Django app
│           └── Django App
│               ├─> MariaDB Container (naboo DB)
│               └─> Remote MySQL (flowr_db)
```

#### Files
- `Dockerfile` - Docker image build
- `docker-compose.prod.yml` - Production compose
- `uwsgi.ini` - uWSGI config
- `nginx.conf` - Nginx config (on host)
- `.env` - Environment variables

#### Deployment Steps

```bash
# 1. On local machine: Build and push image
cd /path/to/Naboo
docker build -t your-registry/naboo:latest .
docker push your-registry/naboo:latest

# 2. On server: Pull and start
ssh user@server
cd /var/www/naboo2
docker-compose -f docker-compose.prod.yml pull
docker-compose -f docker-compose.prod.yml up -d

# 3. Run migrations (first time only)
docker exec naboo-app python manage.py migrate --fake-initial

# 4. Collect static files
docker exec -u root naboo-app python manage.py collectstatic --noinput
docker exec -u root naboo-app chown -R naboo:naboo /app/staticfiles

# 5. Verify
curl http://localhost:8000/health/  # Should return "OK"
curl http://server-ip:9120/         # Should show login page

# 6. Check logs
docker logs naboo-app -f
```

#### Docker Compose (Production)

```yaml
version: '2'

services:
  db:
    image: mariadb:10.11
    container_name: naboo-db
    environment:
      MARIADB_ROOT_PASSWORD: ${DB_ROOT_PASSWORD}
      MARIADB_DATABASE: ${DB_NAME}
      MARIADB_USER: ${DB_USER}
      MARIADB_PASSWORD: ${DB_PASSWORD}
    volumes:
      - naboo_db_data:/var/lib/mysql
    ports:
      - "127.0.0.1:3307:3306"
    restart: unless-stopped

  naboo:
    build: .
    container_name: naboo-app
    depends_on:
      - db
    volumes:
      - ./naboo/staticfiles:/app/staticfiles
      - ./naboo/media:/app/media
      - ./naboo:/app
    env_file:
      - .env
    ports:
      - "127.0.0.1:8000:8000"
    restart: unless-stopped

volumes:
  naboo_db_data:
```

#### Nginx Configuration (Host)

```nginx
upstream django {
    server 127.0.0.1:8000;
}

server {
    listen 9120;
    server_name _;
    client_max_body_size 100M;
    
    access_log /var/log/nginx/naboo2_access.log;
    error_log /var/log/nginx/naboo2_error.log;
    
    location /static/ {
        alias /var/www/naboo2/naboo/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    location /media/ {
        alias /var/www/naboo2/naboo/media/;
        expires 30d;
    }
    
    location / {
        proxy_pass http://django;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300;
        proxy_send_timeout 300;
    }
    
    location /health/ {
        access_log off;
        return 200 "OK\n";
        add_header Content-Type text/plain;
    }
}
```

#### uWSGI Configuration

```ini
[uwsgi]
module = naboo.wsgi:application
chdir = /app
master = true
processes = 4
threads = 2
py-autoreload = 1
http-socket = :8000
vacuum = true
die-on-term = true
logto = /tmp/uwsgi.log
static-map = /static=/app/staticfiles
```

---

## 7. Management Commands

### 7.1 User Mapping Commands

#### create_user_mappings
**Purpose**: Create Django ↔ Flowr user mappings from SQL file

```bash
python manage.py create_user_mappings [OPTIONS]

Options:
  --sql-file PATH    Path to users.sql file (default: users.sql)
  --dry-run          Preview without making changes
```

**Example:**
```bash
python manage.py create_user_mappings --sql-file user_mapping/data/users.sql --dry-run
```

#### revert_user_mapping
**Purpose**: Delete all user mappings

```bash
python manage.py revert_user_mapping [OPTIONS]

Options:
  --dry-run          Preview without making changes
  --no-confirm       Skip confirmation prompt
```

**Example:**
```bash
python manage.py revert_user_mapping --no-confirm
```

---

### 7.2 Client Management Commands

#### deactivate_inactive_clients
**Purpose**: Deactivate clients with no recent job activity

```bash
python manage.py deactivate_inactive_clients [OPTIONS]

Options:
  --months INT       Number of months of inactivity (default: 6)
  --dry-run          Preview without making changes
  --no-backup        Skip SQL backup before changes
```

**Example:**
```bash
python manage.py deactivate_inactive_clients --months 12 --dry-run
```

---

## 8. Troubleshooting

### 8.1 Common Issues

#### Issue: "Unknown column 'Jobs.flowr_user_id'"
**Cause**: Old code referencing removed field  
**Solution**: Field was removed in cleanup. Update code to use cross-database queries instead.

```python
# ❌ Old way (doesn't work)
jobs = Jobs.objects.filter(flowr_user_id=user_id)

# ✅ New way (works)
user_mapping = UserMapping.objects.get(user=request.user)
with connections['flowr_db'].cursor() as cursor:
    cursor.execute("""
        SELECT id, job_number, name
        FROM job
        WHERE creator = %s AND state = 1
    """, [user_mapping.flowr_user_id])
    jobs = cursor.fetchall()
```

---

#### Issue: "Access denied for user 'prod'@'docker-ip'"
**Cause**: MySQL user doesn't have access from Docker container IP  
**Solution**: Grant privileges from Docker network

```sql
-- On MySQL server
GRANT ALL PRIVILEGES ON naboo_staging.* TO 'prod'@'%';
GRANT ALL PRIVILEGES ON flowr_prod.* TO 'flowr_user'@'%';
FLUSH PRIVILEGES;
```

---

#### Issue: "CSRF verification failed"
**Cause**: Missing or incorrect CSRF_TRUSTED_ORIGINS  
**Solution**: Add server URL to .env

```bash
# In .env file
DJANGO_CSRF_TRUSTED_ORIGINS=http://10.9.152.58:9120,http://naboo.andco.lan
```

---

#### Issue: Django queries database at import time
**Cause**: Form choices loaded at module level  
**Solution**: Use lazy-loading in `__init__` method

```python
# ❌ Bad - queries at import
class MyForm(forms.Form):
    choices = forms.ChoiceField(choices=Model.objects.all())

# ✅ Good - queries when form is instantiated
class MyForm(forms.Form):
    choices = forms.ChoiceField(choices=[])
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['choices'].choices = Model.objects.all()
```

---

#### Issue: "ModuleNotFoundError: No module named 'MySQLdb'"
**Cause**: PyMySQL not configured as MySQLdb replacement  
**Solution**: Add to `naboo/__init__.py`

```python
import pymysql
pymysql.install_as_MySQLdb()
```

---

#### Issue: Docker permission denied
**Cause**: User not in docker group  
**Solution**: Add user to docker group

```bash
sudo usermod -aG docker $USER
# Log out and back in
```

---

#### Issue: Static files not found (404)
**Cause**: collectstatic not run or wrong permissions  
**Solution**: Run collectstatic and fix ownership

```bash
docker exec -u root naboo-app python manage.py collectstatic --noinput
docker exec -u root naboo-app chown -R naboo:naboo /app/staticfiles
```

---

### 8.2 Debugging Commands

```bash
# Check Django configuration
python manage.py check

# Test database connections
python manage.py shell
>>> from django.db import connections
>>> connections['default'].cursor()
>>> connections['flowr_db'].cursor()

# View migrations status
python manage.py showmigrations

# Check logs
docker logs naboo-app -f

# Exec into container
docker exec -it naboo-app bash

# Test Nginx config
sudo nginx -t

# Reload Nginx
sudo service nginx reload

# Check ports
netstat -tlnp | grep 8000
netstat -tlnp | grep 9120

# Test uWSGI directly
curl http://localhost:8000/

# Test through Nginx
curl http://server-ip:9120/
```

---

## 9. API & Workflows

### 9.1 Bulk Entry API

#### GET `/bulk/`
**Purpose**: Load bulk entry interface  
**Response**: HTML page with pre-populated data

**Data Loaded:**
- User's departments
- Active clients
- Cost categories
- User's active jobs from flowr_db

---

#### POST `/bulk/save/`
**Purpose**: Save bulk time entries  
**Content-Type**: application/json

**Request Body:**
```json
{
    "start_date": "2025-11-03",
    "end_date": "2025-11-03",
    "section1_lines": [
        {
            "job_number": "12345",
            "client": "ClientX",
            "project": "ProjectY",
            "title": "Job Title",
            "time": "02:30",
            "costcat": "DEV",
            "comment": "Work description",
            "flowr_job_id": 123
        }
    ],
    "section2_lines": [],
    "section3_lines": []
}
```

**Response (Success):**
```json
{
    "success": true,
    "saved_count": 3,
    "errors": []
}
```

**Response (Error):**
```json
{
    "success": false,
    "saved_count": 2,
    "errors": [
        "Error Section 1 job 12345: Invalid time format",
        "Error Section 2: Department not found"
    ]
}
```

---

#### POST `/savelogs/getcostcats/`
**Purpose**: Get cost categories for a job  
**Content-Type**: application/x-www-form-urlencoded

**Request:**
```
flowr_job_id=123
```

**Response:**
```json
{
    "success": true,
    "categories": [
        {"id": 1, "name": "DEV", "description": "Development"},
        {"id": 2, "name": "TEST", "description": "Testing"},
        {"id": 3, "name": "DOC", "description": "Documentation"}
    ]
}
```

---

### 9.2 Authentication Flow

```
1. User hits protected URL (e.g., /bulk/)
   └─> @login_required decorator

2. Not authenticated?
   └─> Redirect to /login/

3. Login Form Submission
   └─> POST /login/
       ├─> Check LDAP (if configured)
       ├─> Check Django auth
       └─> Set session cookie

4. Authenticated
   └─> Redirect to original URL

5. Load UserMapping
   └─> UserMapping.objects.get(user=request.user)
       └─> Get flowr_user_id

6. Query flowr_db
   └─> Use flowr_user_id to fetch user's jobs
```

---

### 9.3 Time Entry Workflow

```
User Perspective:
1. Login → Dashboard
2. Click "Bulk Entry"
3. Select dates
4. See my jobs (auto-populated)
5. Enter time for each job
6. Add comments
7. Click "Save All"
8. See confirmation

Technical Flow:
1. GET /bulk/
   ├─> Authenticate user
   ├─> Get user_mapping.flowr_user_id
   ├─> Query flowr_db for jobs WHERE creator = flowr_user_id
   ├─> Query naboo_staging for depts, clients, costcats
   └─> Render template with data

2. User fills form
   └─> JavaScript validates
       └─> Build JSON payload

3. POST /bulk/save/
   ├─> Parse JSON
   ├─> For each entry:
   │   ├─> Generate unique idx (MD5 hash)
   │   ├─> Validate data
   │   ├─> Create Joblogs record
   │   │   ├─> user = request.user.username
   │   │   ├─> deptid = user's dept
   │   │   ├─> start/end_date
   │   │   ├─> bt = time
   │   │   ├─> comment
   │   │   └─> flowr_job_id
   │   └─> Handle errors
   └─> Return JSON response

4. JavaScript receives response
   ├─> Show success message
   └─> Clear form (optional)
```

---

## 10. Appendix

### 10.1 Key Files Reference

| File | Purpose |
|------|---------|
| `naboo/settings.py` | Central Django configuration |
| `naboo/__init__.py` | PyMySQL initialization |
| `bulk_entry/views.py` | Bulk entry logic |
| `reporting/models.py` | Main database models |
| `reporting/forms.py` | Dynamic forms (lazy-loaded) |
| `user_mapping/models.py` | UserMapping model |
| `Dockerfile` | Docker image build |
| `docker-compose.prod.yml` | Production orchestration |
| `uwsgi.ini` | uWSGI application server config |
| `nginx.conf` | Nginx reverse proxy config |
| `.env` | Environment variables (secrets) |
| `requirements.txt` | Python dependencies |

---

### 10.2 Important Paths

| Path | Description |
|------|-------------|
| `/bulk/` | Bulk time entry interface |
| `/savelogs/` | Individual time entry |
| `/reports/` | Time reports |
| `/admin/` | Django admin interface |
| `/static/` | Static files (CSS, JS, images) |
| `/media/` | User-uploaded files |
| `/health/` | Health check endpoint |

---

### 10.3 Database Ports

| Database | Host | Port | Purpose |
|----------|------|------|---------|
| naboo_staging | localhost | 3307 | Local Django database |
| flowr_db | remote | 3306 | External Flowr database |
| MariaDB (Docker) | db | 3306 | Containerized database |

---

### 10.4 Useful SQL Queries

**Check user mappings:**
```sql
SELECT 
    u.username,
    um.flowr_user_id,
    um.flowr_username
FROM auth_user u
JOIN user_mapping um ON u.id = um.django_user_id;
```

**Check recent time logs:**
```sql
SELECT 
    jl.user,
    jl.number,
    jl.start,
    jl.bt,
    jl.comment
FROM Joblogs jl
WHERE jl.start >= DATE_SUB(NOW(), INTERVAL 7 DAY)
ORDER BY jl.start DESC;
```

**Check active jobs in flowr:**
```sql
USE flowr_db;
SELECT 
    j.id,
    j.job_number,
    j.name,
    c.name as client,
    u.username as creator
FROM job j
LEFT JOIN client c ON j.client_id = c.id
LEFT JOIN users u ON j.creator = u.id
WHERE j.state = 1
ORDER BY j.created DESC;
```

---

### 10.5 Performance Tips

1. **Database Indexing**
   - Index on `Joblogs.user` for user queries
   - Index on `Joblogs.start` for date range queries
   - Index on `Jobs.flowr_job_id` for cross-database lookups

2. **Query Optimization**
   - Use `select_related()` for ForeignKey relationships
   - Use `prefetch_related()` for ManyToMany relationships
   - Limit queryset results with `.only()` or `.values()`

3. **Caching**
   - Cache cost categories (rarely change)
   - Cache department list (rarely change)
   - Use Django's cache framework for expensive queries

4. **Static Files**
   - Use `collectstatic` for production
   - Enable Nginx caching with far-future expires
   - Minify CSS/JS files

5. **Database Connection Pooling**
   - Configure connection pooling in settings
   - Close connections properly
   - Use persistent connections

---

## 📞 Support & Maintenance

### Getting Help
- Check this documentation first
- Review error logs: `docker logs naboo-app`
- Check Django admin for data issues
- Test database connections manually

### Maintenance Tasks
- [ ] Weekly: Check disk space
- [ ] Weekly: Review error logs
- [ ] Monthly: Update dependencies (`pip list --outdated`)
- [ ] Monthly: Database backup
- [ ] Quarterly: Review and archive old logs
- [ ] Yearly: Django version upgrade

### Backup Strategy
```bash
# Backup database
docker exec naboo-db mysqldump -u root -p naboo_staging > backup_$(date +%Y%m%d).sql

# Backup static files
tar -czf static_backup_$(date +%Y%m%d).tar.gz /var/www/naboo2/naboo/staticfiles/

# Backup .env
cp .env .env.backup_$(date +%Y%m%d)
```

---

**Last Updated**: November 3, 2025  
**Maintained By**: Development Team  
**Version**: 2.0

