# Deployment Guide

This document provides a comprehensive checklist and instructions for deploying the User Registration and Login API to production or demo environments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Variables](#environment-variables)
3. [Database Configuration](#database-configuration)
4. [Application Deployment](#application-deployment)
5. [Production Checklist](#production-checklist)
6. [Monitoring and Logging](#monitoring-and-logging)
7. [Scaling Considerations](#scaling-considerations)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

- **Operating System:** Linux (Ubuntu 20.04+ recommended), macOS, or Windows Server
- **Python:** 3.11 or higher
- **Memory:** Minimum 512MB RAM (1GB+ recommended)
- **Disk Space:** Minimum 100MB (depends on database size)
- **Network:** Open port 8000 (or configured port) for incoming HTTP requests

### Software Dependencies

Install required system packages:

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-venv

# macOS (using Homebrew)
brew install python@3.11
```

---

## Environment Variables

### Required Variables

Create a `.env` file in the project root with the following variables:

```bash
# JWT Secret Key (REQUIRED)
# Generate with: python -c "import secrets; print(secrets.token_urlsafe(32))"
# MUST be at least 32 characters
JWT_SECRET_KEY=<your-secure-random-key-min-32-chars>

# Optional: Token expiration in hours (default: 1)
# WARNING: Changing this from 1 violates FR-14 constraint
JWT_EXPIRATION_HOURS=1

# Optional: Bcrypt work factor (default: 12, range: 10-14)
# Higher values = more secure but slower
BCRYPT_WORK_FACTOR=12

# Optional: Database path (default: ./app.db)
# For production, use absolute path
DATABASE_PATH=/var/data/app.db

# Optional: Flask environment (default: production)
# Options: development, production
FLASK_ENV=production
```

### Validation Rules

The application validates all environment variables at startup and will fail fast with clear error messages if validation fails:

- **JWT_SECRET_KEY:** MUST be at least 32 characters. Application fails to start if missing or too short.
- **JWT_EXPIRATION_HOURS:** MUST be 1 (per FR-14 constraint). Warning logged if changed.
- **BCRYPT_WORK_FACTOR:** MUST be between 10 and 14. Application fails to start if outside range.
- **DATABASE_PATH:** Directory MUST exist and be writable. Application fails to start if inaccessible.
- **FLASK_ENV:** MUST be either "development" or "production". Defaults to "production".

### Security Best Practices

1. **Never commit `.env` to version control**
   - Ensure `.env` is in `.gitignore`
   - Use separate `.env` files for development, staging, and production

2. **Generate strong JWT secret keys**
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

3. **Rotate keys periodically**
   - Implement key rotation strategy (e.g., every 90 days)
   - Plan for downtime during key rotation (existing tokens will be invalidated)

4. **Restrict file permissions**
   ```bash
   chmod 600 .env
   ```

---

## Database Configuration

### SQLite Setup

The application uses SQLite with automatic schema initialization.

#### Production Database Path

For production, use an absolute path outside the application directory:

```bash
DATABASE_PATH=/var/data/user-api/app.db
```

Create the directory and set permissions:

```bash
sudo mkdir -p /var/data/user-api
sudo chown <app-user>:<app-group> /var/data/user-api
chmod 755 /var/data/user-api
```

#### SQLite WAL Mode

The application automatically enables Write-Ahead Logging (WAL) mode for better concurrency:

```sql
PRAGMA journal_mode=WAL;
```

WAL mode benefits:
- Concurrent reads during writes
- Better performance for write-heavy workloads
- Reduced lock contention

#### Concurrency Limits

**Important:** SQLite is designed for demo-scale deployment with up to **50 concurrent requests** (per architecture Section 8.2).

If `SQLITE_BUSY` errors occur:
- Application returns `503 Service Unavailable` with `DATABASE_ERROR` code
- Client should retry with exponential backoff
- Consider migrating to PostgreSQL if concurrency exceeds limits

#### Schema Initialization

The database schema is automatically created on first application startup:

1. Application checks if `users` table exists
2. If not found, executes schema creation SQL in a single transaction
3. If creation fails, application startup fails with clear error message
4. Initialization is idempotent (safe to run multiple times)

**Manual initialization is NOT required.**

#### Database Backups

Implement regular backups for production:

```bash
# Create backup directory
sudo mkdir -p /var/backups/user-api

# Backup script (run via cron)
#!/bin/bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_PATH=/var/data/user-api/app.db
BACKUP_DIR=/var/backups/user-api
sqlite3 $DB_PATH ".backup $BACKUP_DIR/app_$TIMESTAMP.db"

# Keep only last 30 days of backups
find $BACKUP_DIR -name "app_*.db" -mtime +30 -delete
```

Add to cron (daily at 2 AM):
```bash
0 2 * * * /usr/local/bin/backup-user-api.sh
```

---

## Application Deployment

### Option 1: Systemd Service (Recommended for Linux)

Create systemd service file `/etc/systemd/system/user-api.service`:

```ini
[Unit]
Description=User Registration and Login API
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/user-api
Environment="PATH=/opt/user-api/venv/bin"
EnvironmentFile=/opt/user-api/.env
ExecStart=/opt/user-api/venv/bin/gunicorn -c gunicorn.conf.py "src.app:create_app()"
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable user-api
sudo systemctl start user-api
sudo systemctl status user-api
```

View logs:
```bash
sudo journalctl -u user-api -f
```

### Option 2: Docker Deployment

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY gunicorn.conf.py .

# Create data directory for database
RUN mkdir -p /var/data

# Expose port
EXPOSE 8000

# Run application
CMD ["gunicorn", "-c", "gunicorn.conf.py", "src.app:create_app()"]
```

Build and run:

```bash
docker build -t user-api .
docker run -d \
  -p 8000:8000 \
  -e JWT_SECRET_KEY="<your-secret-key>" \
  -e DATABASE_PATH="/var/data/app.db" \
  -v /var/data/user-api:/var/data \
  --name user-api \
  user-api
```

### Option 3: Manual Deployment

1. **Create virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install gunicorn
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with production values
   ```

4. **Start Gunicorn:**
   ```bash
   gunicorn -c gunicorn.conf.py "src.app:create_app()"
   ```

---

## Production Checklist

### Pre-Deployment

- [ ] Generate secure `JWT_SECRET_KEY` (min 32 characters)
- [ ] Create `.env` file with all required variables
- [ ] Validate `.env` file permissions (`chmod 600`)
- [ ] Create database directory with correct permissions
- [ ] Test database path is writable
- [ ] Review `gunicorn.conf.py` worker configuration (default: 4 workers)
- [ ] Set `FLASK_ENV=production`
- [ ] Install all dependencies from `requirements.txt`
- [ ] Run test suite to verify functionality

### Deployment

- [ ] Deploy application code to production server
- [ ] Copy `.env` file to production (never commit to git)
- [ ] Run application startup to initialize database schema
- [ ] Verify database schema created successfully
- [ ] Check application logs for startup errors
- [ ] Test `/api/register` endpoint with curl
- [ ] Test `/api/login` endpoint with curl
- [ ] Verify JWT token generation and validation

### Post-Deployment

- [ ] Configure reverse proxy (Nginx/Apache) with HTTPS
- [ ] Set up SSL/TLS certificates (Let's Encrypt recommended)
- [ ] Configure firewall rules (allow only port 443 externally)
- [ ] Set up log rotation for application logs
- [ ] Configure monitoring and alerting
- [ ] Implement database backup strategy
- [ ] Document rollback procedure
- [ ] Create runbook for common issues

---

## Monitoring and Logging

### Application Logs

Gunicorn logs to stdout/stderr by default. Configure log aggregation:

**For systemd:**
```bash
# View logs
sudo journalctl -u user-api -f

# Filter by severity
sudo journalctl -u user-api -p err
```

**For Docker:**
```bash
# View logs
docker logs -f user-api

# Export logs to file
docker logs user-api > /var/log/user-api.log
```

### Key Metrics to Monitor

1. **Application Health:**
   - Response time (target: < 200ms for registration/login)
   - Error rate (5xx responses)
   - Request throughput (requests per second)
   - Worker process status

2. **Database Health:**
   - Database file size growth
   - SQLITE_BUSY errors (indicates concurrency limits reached)
   - Query execution time

3. **Security:**
   - Failed login attempts (401 responses)
   - Duplicate registration attempts (409 responses)
   - Invalid token usage (if token validation implemented)

### Health Check Endpoint

Consider adding a health check endpoint (future enhancement):

```python
@app.route('/health')
def health():
    return {"status": "healthy", "database": "connected"}
```

---

## Scaling Considerations

### Current Limitations (Demo-Scale)

- **Concurrency:** Up to 50 concurrent requests (SQLite limitation)
- **Workers:** 4 Gunicorn workers (optimized for SQLite)
- **Storage:** Single SQLite file (no distributed storage)

### Migration to Production Scale

When scaling beyond 50 concurrent requests:

1. **Migrate to PostgreSQL:**
   ```bash
   # Install PostgreSQL
   sudo apt-get install postgresql postgresql-contrib
   
   # Update DATABASE_PATH to PostgreSQL connection string
   DATABASE_PATH=postgresql://user:password@localhost/user_api
   ```

2. **Increase Gunicorn workers:**
   ```python
   # gunicorn.conf.py
   workers = multiprocessing.cpu_count() * 2 + 1
   ```

3. **Add connection pooling:**
   ```bash
   pip install psycopg2-binary sqlalchemy
   ```

4. **Implement caching (Redis):**
   - Cache JWT tokens for validation
   - Cache user lookups to reduce database queries

5. **Load balancing:**
   - Deploy multiple application instances behind a load balancer (Nginx/HAProxy)
   - Use sticky sessions if needed (though stateless JWT design avoids this)

6. **Horizontal scaling:**
   - Run multiple Gunicorn instances on different servers
   - Use shared PostgreSQL database

---

## Troubleshooting

### Common Issues

#### 1. Application fails to start with "JWT_SECRET_KEY too short"

**Cause:** `JWT_SECRET_KEY` is less than 32 characters

**Solution:**
```bash
# Generate new key
python -c "import secrets; print(secrets.token_urlsafe(32))"
# Update .env file
```

#### 2. Database initialization fails with "Permission denied"

**Cause:** Database directory is not writable by application user

**Solution:**
```bash
# Check directory permissions
ls -ld /var/data/user-api

# Fix permissions
sudo chown <app-user>:<app-group> /var/data/user-api
chmod 755 /var/data/user-api
```

#### 3. 503 DATABASE_ERROR responses under load

**Cause:** SQLite concurrency limits exceeded (SQLITE_BUSY)

**Solutions:**
- Reduce concurrent request load (add rate limiting)
- Migrate to PostgreSQL for production scale
- Increase timeout for SQLite operations

#### 4. Gunicorn workers dying unexpectedly

**Cause:** Worker timeout or memory issues

**Solutions:**
- Increase worker timeout in `gunicorn.conf.py` (default: 30s)
- Check worker memory usage (`ps aux | grep gunicorn`)
- Enable worker restart on memory threshold (`max_requests` config)

#### 5. JWT tokens invalid after deployment

**Cause:** `JWT_SECRET_KEY` changed between deployments

**Solution:**
- Ensure `.env` file copied to production server
- Never change `JWT_SECRET_KEY` without user notification (invalidates all tokens)
- Implement key rotation procedure with grace period

### Debug Mode

For troubleshooting, temporarily enable debug mode (development only):

```bash
# Set in .env
FLASK_ENV=development

# Or run development server
python run.py
```

**WARNING:** Never run debug mode in production (exposes stack traces and allows code execution)

---

## Reverse Proxy Configuration

### Nginx Configuration

Create `/etc/nginx/sites-available/user-api`:

```nginx
server {
    listen 80;
    server_name api.example.com;

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.example.com;

    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/api.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.example.com/privkey.pem;

    # Proxy to Gunicorn
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Security headers
    add_header X-Content-Type-Options nosniff;
    add_header X-Frame-Options DENY;
    add_header X-XSS-Protection "1; mode=block";
}
```

Enable and test:
```bash
sudo ln -s /etc/nginx/sites-available/user-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Security Hardening

### Production Security Checklist

- [ ] HTTPS enabled with valid SSL/TLS certificate
- [ ] Firewall configured (only ports 80/443 open externally)
- [ ] Application runs as non-root user
- [ ] `.env` file has restricted permissions (600)
- [ ] Database file has restricted permissions (600)
- [ ] Security headers configured in reverse proxy
- [ ] Rate limiting implemented (future enhancement)
- [ ] Regular security updates for OS and dependencies
- [ ] Secrets stored in environment variables (never in code)
- [ ] Logs do not contain sensitive data (passwords, tokens)

---

## Support

For issues or questions:

1. Check [README.md](README.md) for API documentation
2. Review [docs/architecture.md](docs/architecture.md) for design details
3. Check application logs for error messages
4. Consult this troubleshooting guide

---

**Deployment Version:** 1.0  
**Last Updated:** 2026-08-23  
**Architecture Version:** 1.1 (Post Design Review)
