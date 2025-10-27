# 🚀 Quick Deployment Guide

## On Your Local Machine

### 1. Build and Push Image
```bash
cd /Users/ri/Desktop/00_CODING_WORKSPACE/PYTHON/WEB/Naboo

# Build image
docker build -t your-dockerhub-username/naboo:latest .

# Login to Docker Hub
docker login

# Push
docker push your-dockerhub-username/naboo:latest
```

---

## On Ubuntu 14.04 Server

### 1. Install docker-compose
```bash
sudo curl -L "https://github.com/docker/compose/releases/download/1.29.2/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

### 2. Create Project Directory
```bash
mkdir -p /var/www/naboo2
cd /var/www/naboo2
```

### 3. Create Files

**docker-compose.prod.yml:**
```yaml
version: '2'

services:
  naboo:
    image: your-dockerhub-username/naboo:latest
    container_name: naboo-app
    volumes:
      - ./staticfiles:/app/staticfiles
      - ./media:/app/media
    env_file:
      - .env
    ports:
      - "127.0.0.1:8000:8000"
    restart: unless-stopped
```

**Create .env:**
```bash
nano .env
```

Add your production values:
```bash
DJANGO_SECRET_KEY=your-production-secret-key
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your-domain.com

DB_ENGINE=django.db.backends.mysql
DB_HOST=your-db-host
DB_PORT=3306
DB_NAME=naboo_staging
DB_USER=naboo_user
DB_PASSWORD=your-db-password

FLOWR_DB_ENGINE=django.db.backends.mysql
FLOWR_DB_HOST=your-db-host
FLOWR_DB_PORT=3306
FLOWR_DB_NAME=flowr_db
FLOWR_DB_USER=flowr_user
FLOWR_DB_PASSWORD=your-db-password
```

### 4. Start Container
```bash
# Pull image from Docker Hub
docker-compose -f docker-compose.prod.yml pull

# Start container
docker-compose -f docker-compose.prod.yml up -d

# Collect static files
docker-compose -f docker-compose.prod.yml exec naboo python manage.py collectstatic --noinput

# Check logs
docker-compose -f docker-compose.prod.yml logs -f
```

### 5. Configure Nginx on Host
```bash
sudo nano /etc/nginx/sites-available/naboo
```

Add:
```nginx
upstream django {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com;
    client_max_body_size 100M;

    location /static/ {
        alias /var/www/naboo2/staticfiles/;
        expires 30d;
    }

    location /media/ {
        alias /var/www/naboo2/media/;
        expires 30d;
    }

    location / {
        uwsgi_pass django;
        include uwsgi_params;
    }
}
```

Enable and reload:
```bash
sudo ln -s /etc/nginx/sites-available/naboo /etc/nginx/sites-enabled/
sudo nginx -t
sudo service nginx reload
```

### 6. Test
```bash
curl http://localhost/
```

---

## ✅ Done!

Your app is now running with:
- Modern Python 3.13 + Django 5 (in Docker)
- Static files served by host nginx
- External databases
- All secrets in .env

