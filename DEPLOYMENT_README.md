# 🚀 Naboo - Docker Deployment Guide (External Databases)

## 📋 Architecture

```
┌─────────────┐
│   Browser   │
└──────┬──────┘
       │ HTTP :80
       ▼
┌─────────────────┐
│  Nginx (Alpine) │ ← Serves static files
│   Port: 80      │ ← Reverse proxy
└────────┬────────┘
         │ uWSGI socket
         ▼
┌─────────────────┐
│ Django + uWSGI  │
│   naboo:8000    │
└────────┬────────┘
         │
         ├──► External MariaDB (naboo_staging)
         └──► External MariaDB (flowr_db)
```

---

## 🏗️ Files Created

```
Naboo/
├── Dockerfile                 # Django app container
├── docker-compose.prod.yml    # Production setup (no DB services)
├── nginx.conf                 # Nginx configuration
├── .env.example               # Environment variables template
├── .gitignore                 # Git ignore rules
├── naboo/
│   ├── uwsgi.ini             # uWSGI settings
│   └── naboo/
│       └── settings.py        # Django settings (uses .env)
└── DEPLOYMENT_README.md       # This file
```

---

## 🚀 Quick Start

### 1. Setup Environment Variables

```bash
# Copy the example file
cp .env.example .env

# Edit with your actual values
nano .env
```

**Required variables in `.env`:**
```bash
DJANGO_SECRET_KEY=your-super-secret-key-change-this
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your-domain.com,localhost

# Database credentials for naboo_staging
DB_HOST=your-db-server.com
DB_PORT=3306
DB_NAME=naboo_staging
DB_USER=naboo_user
DB_PASSWORD=your-secure-password

# Database credentials for flowr_db
FLOWR_DB_HOST=your-db-server.com
FLOWR_DB_PORT=3306
FLOWR_DB_NAME=flowr_db
FLOWR_DB_USER=flowr_user
FLOWR_DB_PASSWORD=your-secure-password
```

### 2. Build and Start

```bash
# Build the Django image
docker-compose -f docker-compose.prod.yml build

# Start services
docker-compose -f docker-compose.prod.yml up -d

# Check logs
docker-compose -f docker-compose.prod.yml logs -f naboo
```

### 3. Initialize (First Time Only)

```bash
# Run migrations (use --fake if tables already exist)
docker-compose -f docker-compose.prod.yml exec naboo python manage.py migrate --fake

# Collect static files
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput

# Create superuser (optional)
docker-compose -f docker-compose.prod.yml exec naboo python manage.py createsuperuser
```

### 4. Access

- **Application**: http://localhost/ (or your domain)
- **Admin**: http://localhost/admin/
- **Bulk Entry**: http://localhost/bulk/

---

## 🔐 Environment Variables Reference

### Django Settings
| Variable | Default | Description |
|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | (required) | Django secret key |
| `DJANGO_DEBUG` | `False` | Enable debug mode |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated list |
| `DJANGO_SETTINGS_MODULE` | `naboo.settings` (default) | Settings module |

### Database - naboo_staging
| Variable | Default | Description |
|----------|---------|-------------|
| `DB_ENGINE` | `django.db.backends.mysql` | Database engine |
| `DB_HOST` | `localhost` | Database host |
| `DB_PORT` | `3306` | Database port |
| `DB_NAME` | `naboo_staging` | Database name |
| `DB_USER` | `naboo_staging` | Database user |
| `DB_PASSWORD` | (required) | Database password |

### Database - flowr_db
| Variable | Default | Description |
|----------|---------|-------------|
| `FLOWR_DB_HOST` | `localhost` | Database host |
| `FLOWR_DB_PORT` | `3306` | Database port |
| `FLOWR_DB_NAME` | `flowr_db` | Database name |
| `FLOWR_DB_USER` | `flowr_db` | Database user |
| `FLOWR_DB_PASSWORD` | (required) | Database password |

### Security (HTTPS)
| Variable | Default | Description |
|----------|---------|-------------|
| `SECURE_SSL_REDIRECT` | `False` | Redirect HTTP to HTTPS |
| `SESSION_COOKIE_SECURE` | `False` | Secure session cookies |
| `CSRF_COOKIE_SECURE` | `False` | Secure CSRF cookies |
| `SECURE_HSTS_SECONDS` | `0` | HTTP Strict Transport Security |

### Other
| Variable | Default | Description |
|----------|---------|-------------|
| `NGINX_PORT` | `80` | Nginx listen port |

---

## 📁 Static Files - How It Works

### 1. **Collection Phase**
```bash
# During first deployment
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput
```
Collects all static files into `/app/staticfiles/`

### 2. **Volume Sharing**
```yaml
volumes:
  - static_volume:/app/staticfiles  # Shared between naboo and nginx
```

### 3. **Nginx Serves Static Files**
```nginx
location /static/ {
    alias /app/staticfiles/;
    expires 30d;
}
```
Nginx serves files directly (no Django overhead)

---

## 🔧 Common Commands

### Application Management
```bash
# View logs
docker-compose -f docker-compose.prod.yml logs -f naboo

# Restart application
docker-compose -f docker-compose.prod.yml restart naboo

# Run Django shell
docker-compose -f docker-compose.prod.yml exec naboo python manage.py shell

# Run management command
docker-compose -f docker-compose.prod.yml exec naboo python manage.py <command>
```

### Static Files
```bash
# Recollect static files
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput --clear

# Check static files
docker-compose -f docker-compose.prod.yml exec naboo ls -la /app/staticfiles/
```

### Container Management
```bash
# Stop all services
docker-compose -f docker-compose.prod.yml down

# Rebuild and restart
docker-compose -f docker-compose.prod.yml up -d --build

# View all containers
docker-compose -f docker-compose.prod.yml ps

# Remove everything (including volumes)
docker-compose -f docker-compose.prod.yml down -v
```

---

## 🔄 Update Deployment

### Update Code
```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose -f docker-compose.prod.yml up -d --build

# Run migrations if needed
docker-compose -f docker-compose.prod.yml exec naboo python manage.py migrate

# Collect static files
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput
```

### Update Environment Variables
```bash
# Edit .env file
nano .env

# Restart to apply changes
docker-compose -f docker-compose.prod.yml restart naboo
```

---

## 🔐 Database Connection

### From Host to Container
Databases are external, so no port mapping needed. Django connects directly from container to your database servers.

### Test Connection
```bash
# Test database connection
docker-compose -f docker-compose.prod.yml exec naboo python manage.py dbshell

# Or check connection manually
docker-compose -f docker-compose.prod.yml exec naboo python manage.py shell -c "
from django.db import connections
with connections['default'].cursor() as c:
    c.execute('SELECT 1')
    print('✅ naboo_staging connected')
with connections['flowr_db'].cursor() as c:
    c.execute('SELECT 1')
    print('✅ flowr_db connected')
"
```

### Firewall Rules
Ensure your database server allows connections from:
- Docker container IP range (usually 172.x.x.x)
- Or your host IP if using host networking

---

## 🐛 Troubleshooting

### Can't connect to database
```bash
# Check environment variables
docker-compose -f docker-compose.prod.yml exec naboo env | grep DB

# Test DNS resolution
docker-compose -f docker-compose.prod.yml exec naboo ping your-db-host

# Check database credentials
docker-compose -f docker-compose.prod.yml exec naboo python manage.py check --database default
```

### Static files not loading
```bash
# Recollect
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput --clear

# Check nginx
docker-compose -f docker-compose.prod.yml logs nginx

# Verify files exist
docker-compose -f docker-compose.prod.yml exec nginx ls -la /app/staticfiles/
```

### Application errors
```bash
# Check application logs
docker-compose -f docker-compose.prod.yml logs -f naboo

# Check Django settings
docker-compose -f docker-compose.prod.yml exec naboo python manage.py check

# Debug mode (temporarily)
# Edit .env: DJANGO_DEBUG=True
docker-compose -f docker-compose.prod.yml restart naboo
```

---

## 📊 Monitoring

### Health Checks
```bash
# Application health
curl http://localhost/health/

# Nginx status
docker-compose -f docker-compose.prod.yml exec nginx nginx -t

# Container status
docker-compose -f docker-compose.prod.yml ps
```

### Logs
```bash
# All logs
docker-compose -f docker-compose.prod.yml logs -f

# Django logs
docker-compose -f docker-compose.prod.yml exec naboo tail -f /tmp/django.log

# Nginx logs
docker-compose -f docker-compose.prod.yml logs nginx
```

---

## 🔒 Production Checklist

Before going live:

- [ ] Generate new `DJANGO_SECRET_KEY` (use `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
- [ ] Set `DJANGO_DEBUG=False` in `.env`
- [ ] Update `DJANGO_ALLOWED_HOSTS` with your actual domain
- [ ] Use strong database passwords
- [ ] Enable HTTPS (update nginx + Django settings)
- [ ] Configure firewall to allow only necessary ports
- [ ] Set up database backups
- [ ] Configure log rotation
- [ ] Test disaster recovery procedures
- [ ] Set up monitoring/alerting
- [ ] Document your specific deployment

---

## 🔐 SSL/HTTPS Setup

### 1. Get SSL Certificate
```bash
# Using Let's Encrypt
certbot certonly --standalone -d your-domain.com
```

### 2. Update nginx.conf
```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    # ... rest of config
}

server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}
```

### 3. Update .env
```bash
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
```

### 4. Mount certificates in docker-compose
```yaml
nginx:
  volumes:
    - /etc/letsencrypt:/etc/letsencrypt:ro
```

---

## 🎯 Performance Tips

1. **Database connection pooling**: Already configured in Django
2. **Static file caching**: Nginx serves with 30-day expiry
3. **uWSGI workers**: Adjust in `uwsgi.ini` based on CPU cores
4. **Database indexing**: Review your queries
5. **CDN**: Consider CloudFlare for global distribution

---

## 📞 Support

- **Documentation**: `/naboo/bulk_entry/README.md`
- **Architecture**: `/ARCHITECTURE_2_BASES.md`
- **Client Deactivation**: `python manage.py deactivate_inactive_clients --help`

---

**Created**: October 27, 2025  
**Updated**: Configured for external databases + .env  
**Status**: Production Ready  
**Stack**: Django 5.2 + uWSGI + Nginx + External MariaDB
