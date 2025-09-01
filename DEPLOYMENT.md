# 🚀 ThaiAMB Deployment Guide

## 📋 Prerequisites

- Python 3.11+
- PostgreSQL (recommended) or SQLite
- Nginx (recommended)
- SSL Certificate (for HTTPS)

## 🔧 Environment Setup

### 1. Create Environment File
```bash
cp .env.example .env
# Edit .env with your production values
```

### 2. Required Environment Variables
```bash
FLASK_ENV=production
SECRET_KEY=your-super-secret-key-here
DATABASE_URL=postgresql://user:pass@localhost/thaiamb_db
SESSION_COOKIE_SECURE=true
SESSION_COOKIE_DOMAIN=yourdomain.com
```

## 🐳 Docker Deployment

### Quick Start
```bash
# Build and run
docker build -t thaiamb .
docker run -d -p 8000:8000 --env-file .env thaiamb

# Or use docker-compose
docker-compose up -d
```

### Production Docker
```bash
# Build production image
docker build -f Dockerfile.prod -t thaiamb:prod .

# Run with production settings
docker run -d \
  -p 8000:8000 \
  --env-file .env \
  --name thaiamb-prod \
  thaiamb:prod
```

## 🐍 Direct Python Deployment

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Environment
```bash
export FLASK_ENV=production
export SECRET_KEY=your-secret-key
```

### 3. Run with Gunicorn
```bash
gunicorn --bind 0.0.0.0:8000 --workers 4 --timeout 120 wsgi:app
```

## 🌐 Nginx Configuration

### Basic Nginx Config
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    location /static/ {
        alias /path/to/thaiamb/static/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

## 🔒 Security Checklist

### ✅ Production Security
- [ ] `SECRET_KEY` is strong and unique
- [ ] `SESSION_COOKIE_SECURE=true` (HTTPS required)
- [ ] `DEBUG=False`
- [ ] Database uses strong passwords
- [ ] SSL/TLS certificate installed
- [ ] Firewall configured
- [ ] Regular security updates

### ✅ Access Control
- [ ] Admin accounts secured
- [ ] Role-based permissions working
- [ ] Rate limiting enabled
- [ ] Bot protection active
- [ ] CSRF protection enabled

## 📊 Monitoring

### Health Check
```bash
curl -f http://localhost:8000/health || exit 1
```

### Logs
```bash
# Application logs
tail -f logs/app.log

# Nginx logs
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

## 🚨 Troubleshooting

### Common Issues
1. **Port already in use**: Change port in config
2. **Database connection**: Check DATABASE_URL
3. **Permission denied**: Check file permissions
4. **Static files not loading**: Check Nginx config

### Debug Mode
```bash
# Temporarily enable debug
export FLASK_ENV=development
export FLASK_DEBUG=1
```

## 📈 Performance Tips

- Use PostgreSQL for production
- Enable Nginx caching
- Use CDN for static files
- Monitor memory usage
- Set appropriate worker count

## 🔄 Updates

### Update Application
```bash
git pull origin main
docker-compose down
docker-compose up -d --build
```

### Database Migrations
```bash
# Backup first
pg_dump thaiamb_db > backup.sql

# Update schema
python manage.py db upgrade
```

## 📞 Support

For deployment issues, check:
1. Logs for error messages
2. Environment variables
3. Database connectivity
4. Network configuration
5. File permissions
