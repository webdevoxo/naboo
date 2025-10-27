# Naboo Django Application - Production Dockerfile
FROM python:3.13-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    libldap2-dev \
    libsasl2-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for caching)
COPY naboo/requirements.txt /app/

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt && \
    pip install uwsgi

# Copy project
COPY naboo/ /app/

# Create static files directory
RUN mkdir -p /app/staticfiles /app/media

# Collect static files (will fail if DB not accessible, so we use --noinput --clear)
# We'll run this again after deployment with proper DB connection
RUN python manage.py collectstatic --noinput --clear || true

# Create non-root user
RUN useradd -m -u 1000 naboo && \
    chown -R naboo:naboo /app

USER naboo

# Expose port
EXPOSE 8000

# Run uWSGI
CMD ["uwsgi", "--ini", "/app/uwsgi.ini"]
