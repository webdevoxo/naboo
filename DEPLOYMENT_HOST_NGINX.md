# 🚀 Naboo Deployment with Host Nginx

## 📋 Architecture

```
┌─────────────┐
│   Browser   │
└──────┬──────┘
       │ HTTP :80
       ▼
┌─────────────────┐
│ Host Nginx      │ ← Installed on server
│   Port: 80      │ ← Serves static files from host
└────────┬────────┘
         │ HTTP/uWSGI
         ▼
┌─────────────────┐
│ Docker Container│
│ Django + uWSGI  │
│   Port: 8000    │ ← Exposed to host only
└─────────────────┘
         │
         ├──► Remote DB (naboo_staging)
         └──► Remote DB (flowr_db)
```

---

## 🏗️ Setup

### 1. Configure Environment Variables

```bash
cd /path/to/Naboo
cp .env.example .env
nano .env
```

**Required variables:**
```bash
DJANGO_SECRET_KEY=your-unique-secret-key
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your-domain.com,www.your-domain.com

# Your remote database
DB_HOST=your-db-server.com
DB_PORT=3306
DB_NAME=naboo_staging
DB_USER=naboo_user
DB_PASSWORD=secure-password

# Your remote flowr database
FLOWR_DB_HOST=your-db-server.com
FLOWR_DB_PORT=3306
FLOWR_DB_NAME=flowr_db
FLOWR_DB_USER=flowr_user
FLOWR_DB_PASSWORD=secure-password
```

---

### 2. Build and Start Docker Container

```bash
# Build image
docker-compose -f docker-compose.prod.yml build

# Start container
docker-compose -f docker-compose.prod.yml up -d

# Verify it's running
docker ps | grep naboo-app
```

The container exposes port 8000 on localhost only (not publicly accessible).

---

### 3. Collect Static Files

```bash
# Collect to host directory
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput

# Verify files exist on host
ls -la ./naboo/staticfiles/
```

Static files are now in: `/path/to/Naboo/naboo/staticfiles/`

---

### 4. Configure Host Nginx

Edit your nginx configuration (e.g., `/etc/nginx/sites-available/naboo`):

```nginx
upstream django {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    client_max_body_size 100M;

    # Logging
    access_log /var/log/nginx/naboo_access.log;
    error_log /var/log/nginx/naboo_error.log;

    # Static files (served directly from host filesystem)
    location /static/ {
        alias /path/to/Naboo/naboo/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # Media files
    location /media/ {
        alias /path/to/Naboo/naboo/media/;
        expires 30d;
    }

    # Django application (proxy to Docker container)
    location / {
        uwsgi_pass django;
        include uwsgi_params;
        
        # Timeouts
        uwsgi_read_timeout 300;
        uwsgi_send_timeout 300;
        
        # Headers
        uwsgi_param Host $host;
        uwsgi_param X-Real-IP $remote_addr;
        uwsgi_param X-Forwarded-For $proxy_add_x_forwarded_for;
        uwsgi_param X-Forwarded-Proto $scheme;
    }

    # Health check
    location /health/ {
        access_log off;
        return 200 "OK\n";
        add_header Content-Type text/plain;
    }
}
```

**Important:** Replace `/path/to/Naboo/` with your actual path!

---

### 5. Enable and Reload Nginx

```bash
# Enable site (if using sites-available)
sudo ln -s /etc/nginx/sites-available/naboo /etc/nginx/sites-enabled/

# Test configuration
sudo nginx -t

# Reload nginx
sudo systemctl reload nginx
```

---

## 📁 Static Files Flow

```
1. Build Docker image
   └─> collectstatic runs (inside container)

2. Volume mount
   └─> ./naboo/staticfiles (host) ← /app/staticfiles (container)

3. Nginx reads from host
   └─> /path/to/Naboo/naboo/staticfiles/ (directly from filesystem)

4. Browser requests /static/admin/css/base.css
   └─> Nginx serves from host filesystem (FAST!)
```

---

## 🔧 Quick Reference

### Start/Stop
```bash
# Start
docker-compose -f docker-compose.prod.yml up -d

# Stop
docker-compose -f docker-compose.prod.yml down

# Restart
docker-compose -f docker-compose.prod.yml restart

# View logs
docker-compose -f docker-compose.prod.yml logs -f naboo
```

### Update Static Files
```bash
# After modifying CSS/JS
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput

# Nginx automatically serves updated files (no reload needed)
```

### Update Code
```bash
# Pull/modify code
git pull

# Rebuild and restart
docker-compose -f docker-compose.prod.yml up -d --build
```

---

## ✅ **Deployment Checklist**

- [ ] `.env` file created with production values
- [ ] `DJANGO_DEBUG=False`
- [ ] `DJANGO_SECRET_KEY` changed
- [ ] `DJANGO_ALLOWED_HOSTS` set to your domain
- [ ] Database credentials configured
- [ ] Build Docker image: `docker-compose -f docker-compose.prod.yml build`
- [ ] Start container: `docker-compose -f docker-compose.prod.yml up -d`
- [ ] Collect static files: `docker exec naboo-app python manage.py collectstatic --noinput`
- [ ] Configure host nginx with correct paths
- [ ] Test nginx config: `sudo nginx -t`
- [ ] Reload nginx: `sudo systemctl reload nginx`
- [ ] Test application: `curl http://localhost/`

---

## 🎯 **Summary**

You only need to:
1. ✅ Edit `.env` with production values
2. ✅ Run `docker-compose -f docker-compose.prod.yml build`
3. ✅ Run `docker-compose -f docker-compose.prod.yml up -d`
4. ✅ Configure your host nginx (copy from `nginx.conf` template)
5. ✅ Reload nginx

**That's it!** The container runs on localhost:8000, nginx proxies to it. 🚀

