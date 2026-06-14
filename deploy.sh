#!/bin/bash
echo "🚀 Creating Deployment Scripts for API Gateway"
mkdir -p deployment
cd deployment

####################################
# 1. Systemd Service File
####################################
echo "📝 Creating systemd service file..."
cat > api-gateway.service <<'EOF'
[Unit]
Description=API Gateway Service
After=network.target

[Service]
Type=simple
User=gateway
Group=gateway
WorkingDirectory=/opt/api-gateway
Environment="PATH=/opt/api-gateway/venv/bin"
EnvironmentFile=/opt/api-gateway/.env
ExecStart=/opt/api-gateway/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always
RestartSec=10
StandardOutput=append:/var/log/api-gateway/access.log
StandardError=append:/var/log/api-gateway/error.log

# Security
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/log/api-gateway

[Install]
WantedBy=multi-user.target
EOF

####################################
# 2. Nginx Configuration
####################################
echo "🌐 Creating Nginx configuration..."
cat > nginx-gateway.conf <<'EOF'
# Upstream configuration
upstream api_gateway {
    least_conn;
    server 127.0.0.1:8000 max_fails=3 fail_timeout=30s;
    # Add more instances if scaling
    # server 127.0.0.1:8001 max_fails=3 fail_timeout=30s;
    # server 127.0.0.1:8002 max_fails=3 fail_timeout=30s;
}

# Rate limiting
limit_req_zone $binary_remote_addr zone=gateway_limit:10m rate=100r/m;
limit_conn_zone $binary_remote_addr zone=gateway_conn:10m;

# HTTP to HTTPS redirect
server {
    listen 80;
    listen [::]:80;
    server_name gateway.yourdomain.com;
    
    # Let's Encrypt verification
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }
    
    # Redirect to HTTPS
    location / {
        return 301 https://$server_name$request_uri;
    }
}

# HTTPS server
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name gateway.yourdomain.com;
    
    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/gateway.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/gateway.yourdomain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Logging
    access_log /var/log/nginx/gateway-access.log;
    error_log /var/log/nginx/gateway-error.log;
    
    # Client settings
    client_max_body_size 10M;
    client_body_timeout 60s;
    
    # Proxy settings
    proxy_connect_timeout 60s;
    proxy_send_timeout 60s;
    proxy_read_timeout 60s;
    
    # Rate limiting
    limit_req zone=gateway_limit burst=20 nodelay;
    limit_conn gateway_conn 10;
    
    # Health check endpoint (bypass rate limit)
    location /health {
        proxy_pass http://api_gateway;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # No rate limit for health checks
        limit_req off;
        limit_conn off;
    }
    
    # Main proxy
    location / {
        proxy_pass http://api_gateway;
        proxy_http_version 1.1;
        
        # Headers
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # Buffering
        proxy_buffering on;
        proxy_buffer_size 4k;
        proxy_buffers 8 4k;
        proxy_busy_buffers_size 8k;
    }
    
    # Static files (if any)
    location /static/ {
        alias /opt/api-gateway/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
EOF

####################################
# 3. Deploy Script
####################################
echo "📦 Creating deploy script..."
cat > deploy.sh <<'EOF'
#!/bin/bash
set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Deploying API Gateway${NC}"

# Configuration
APP_NAME="api-gateway"
APP_DIR="/opt/${APP_NAME}"
APP_USER="gateway"
REPO_URL="git@github.com:yourcompany/api-gateway.git"  # Change this
BRANCH="main"

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}Please run as root (use sudo)${NC}"
    exit 1
fi

# Step 1: Create user if not exists
echo -e "${YELLOW}Creating application user...${NC}"
if ! id "$APP_USER" &>/dev/null; then
    useradd -r -s /bin/bash -d "$APP_DIR" -m "$APP_USER"
    echo -e "${GREEN}✓ User created${NC}"
else
    echo -e "${GREEN}✓ User already exists${NC}"
fi

# Step 2: Install system dependencies
echo -e "${YELLOW}Installing system dependencies...${NC}"
apt-get update
apt-get install -y \
    python3.11 \
    python3.11-venv \
    python3-pip \
    nginx \
    git \
    curl \
    certbot \
    python3-certbot-nginx

echo -e "${GREEN}✓ System dependencies installed${NC}"

# Step 3: Clone or update repository
echo -e "${YELLOW}Deploying application code...${NC}"
if [ -d "$APP_DIR/app" ]; then
    echo "Updating existing installation..."
    cd "$APP_DIR"
    sudo -u "$APP_USER" git pull origin "$BRANCH"
else
    echo "Fresh installation..."
    sudo -u "$APP_USER" git clone -b "$BRANCH" "$REPO_URL" "$APP_DIR"
fi
echo -e "${GREEN}✓ Code deployed${NC}"

# Step 4: Setup Python virtual environment
echo -e "${YELLOW}Setting up Python environment...${NC}"
cd "$APP_DIR"
if [ ! -d "venv" ]; then
    sudo -u "$APP_USER" python3.11 -m venv venv
fi
sudo -u "$APP_USER" venv/bin/pip install --upgrade pip
sudo -u "$APP_USER" venv/bin/pip install -r requirements.txt
echo -e "${GREEN}✓ Python environment ready${NC}"

# Step 5: Setup environment file
echo -e "${YELLOW}Configuring environment...${NC}"
if [ ! -f "$APP_DIR/.env" ]; then
    echo "Creating .env file..."
    cat > "$APP_DIR/.env" <<EOL
APP_NAME=API Gateway
VERSION=1.0.0
DEBUG=false

SECRET_KEY=$(openssl rand -hex 32)
ALGORITHM=HS256

RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60

PROXY_TIMEOUT=30
PROXY_MAX_RETRIES=3

# Configure your services here
SERVICE_AUTH_URL=http://localhost:8001
SERVICE_USERS_URL=http://localhost:8002
SERVICE_PRODUCTS_URL=http://localhost:8003
EOL
    chown "$APP_USER:$APP_USER" "$APP_DIR/.env"
    chmod 600 "$APP_DIR/.env"
    echo -e "${YELLOW}⚠️  Please edit $APP_DIR/.env with your service URLs${NC}"
else
    echo -e "${GREEN}✓ .env file exists${NC}"
fi

# Step 6: Setup logging
echo -e "${YELLOW}Setting up logging...${NC}"
mkdir -p /var/log/"$APP_NAME"
chown "$APP_USER:$APP_USER" /var/log/"$APP_NAME"
echo -e "${GREEN}✓ Logging configured${NC}"

# Step 7: Setup systemd service
echo -e "${YELLOW}Installing systemd service...${NC}"
cp deployment/api-gateway.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable "$APP_NAME"
echo -e "${GREEN}✓ Systemd service installed${NC}"

# Step 8: Setup Nginx
echo -e "${YELLOW}Configuring Nginx...${NC}"
cp deployment/nginx-gateway.conf /etc/nginx/sites-available/"$APP_NAME"
ln -sf /etc/nginx/sites-available/"$APP_NAME" /etc/nginx/sites-enabled/"$APP_NAME"

# Remove default site if exists
rm -f /etc/nginx/sites-enabled/default

# Test Nginx configuration
nginx -t
echo -e "${GREEN}✓ Nginx configured${NC}"

# Step 9: Setup SSL (Let's Encrypt)
echo -e "${YELLOW}Setting up SSL...${NC}"
read -p "Enter your domain name (e.g., gateway.yourdomain.com): " DOMAIN
read -p "Enter your email for SSL certificates: " EMAIL

if [ ! -z "$DOMAIN" ] && [ ! -z "$EMAIL" ]; then
    # Update Nginx config with actual domain
    sed -i "s/gateway.yourdomain.com/$DOMAIN/g" /etc/nginx/sites-available/"$APP_NAME"
    
    # Obtain SSL certificate
    certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "$EMAIL"
    echo -e "${GREEN}✓ SSL configured${NC}"
else
    echo -e "${YELLOW}⚠️  Skipping SSL setup. Configure manually later.${NC}"
fi

# Step 10: Setup firewall (UFW)
echo -e "${YELLOW}Configuring firewall...${NC}"
if command -v ufw &> /dev/null; then
    ufw allow 22/tcp    # SSH
    ufw allow 80/tcp    # HTTP
    ufw allow 443/tcp   # HTTPS
    ufw --force enable
    echo -e "${GREEN}✓ Firewall configured${NC}"
else
    echo -e "${YELLOW}⚠️  UFW not installed. Please configure firewall manually.${NC}"
fi

# Step 11: Start services
echo -e "${YELLOW}Starting services...${NC}"
systemctl restart "$APP_NAME"
systemctl restart nginx

# Step 12: Verify deployment
echo -e "${YELLOW}Verifying deployment...${NC}"
sleep 3

# Check if service is running
if systemctl is-active --quiet "$APP_NAME"; then
    echo -e "${GREEN}✓ API Gateway is running${NC}"
else
    echo -e "${RED}✗ API Gateway failed to start${NC}"
    systemctl status "$APP_NAME"
    exit 1
fi

# Check if Nginx is running
if systemctl is-active --quiet nginx; then
    echo -e "${GREEN}✓ Nginx is running${NC}"
else
    echo -e "${RED}✗ Nginx failed to start${NC}"
    systemctl status nginx
    exit 1
fi

# Test health endpoint
echo -e "${YELLOW}Testing health endpoint...${NC}"
if curl -f http://localhost:8000/health &>/dev/null; then
    echo -e "${GREEN}✓ Health check passed${NC}"
else
    echo -e "${RED}✗ Health check failed${NC}"
    exit 1
fi

# Summary
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}🎉 Deployment Complete!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "Application Directory: ${YELLOW}$APP_DIR${NC}"
echo -e "Service Status: ${GREEN}systemctl status $APP_NAME${NC}"
echo -e "View Logs: ${GREEN}journalctl -u $APP_NAME -f${NC}"
echo -e "Nginx Logs: ${GREEN}/var/log/nginx/gateway-*.log${NC}"
echo -e "App Logs: ${GREEN}/var/log/$APP_NAME/*.log${NC}"
echo ""
echo -e "${YELLOW}⚠️  Next Steps:${NC}"
echo "1. Edit $APP_DIR/.env with your service URLs"
echo "2. Restart service: systemctl restart $APP_NAME"
echo "3. Test: curl https://$DOMAIN/health"
echo ""
EOF

chmod +x deploy.sh

####################################
# 4. Update Script
####################################
echo "🔄 Creating update script..."
cat > update.sh <<'EOF'
#!/bin/bash
set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

APP_NAME="api-gateway"
APP_DIR="/opt/${APP_NAME}"

echo -e "${GREEN}🔄 Updating API Gateway${NC}"

# Pull latest code
echo -e "${YELLOW}Pulling latest code...${NC}"
cd "$APP_DIR"
sudo -u gateway git pull origin main

# Update dependencies
echo -e "${YELLOW}Updating dependencies...${NC}"
sudo -u gateway venv/bin/pip install -r requirements.txt

# Restart service
echo -e "${YELLOW}Restarting service...${NC}"
systemctl restart "$APP_NAME"

# Wait and check
sleep 3
if systemctl is-active --quiet "$APP_NAME"; then
    echo -e "${GREEN}✓ Update complete and service running${NC}"
else
    echo -e "${RED}✗ Service failed to start${NC}"
    systemctl status "$APP_NAME"
    exit 1
fi
EOF

chmod +x update.sh

####################################
# 5. Rollback Script
####################################
echo "⏮️ Creating rollback script..."
cat > rollback.sh <<'EOF'
#!/bin/bash
set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

APP_NAME="api-gateway"
APP_DIR="/opt/${APP_NAME}"

echo -e "${YELLOW}Rolling back to previous version...${NC}"

cd "$APP_DIR"

# Get previous commit
PREVIOUS_COMMIT=$(git rev-parse HEAD~1)

echo "Rolling back to commit: $PREVIOUS_COMMIT"

# Rollback
sudo -u gateway git reset --hard "$PREVIOUS_COMMIT"

# Reinstall dependencies
sudo -u gateway venv/bin/pip install -r requirements.txt

# Restart
systemctl restart "$APP_NAME"

sleep 3
if systemctl is-active --quiet "$APP_NAME"; then
    echo -e "${GREEN}✓ Rollback complete${NC}"
else
    echo -e "${RED}✗ Service failed to start after rollback${NC}"
    exit 1
fi
EOF

chmod +x rollback.sh

####################################
# 6. Monitoring Script
####################################
echo "📊 Creating monitoring script..."
cat > monitor.sh <<'EOF'
#!/bin/bash

APP_NAME="api-gateway"

echo "=== API Gateway Status ==="
echo ""

# Service status
echo "🔧 Service Status:"
systemctl status "$APP_NAME" --no-pager | head -n 10
echo ""

# Resource usage
echo "💾 Resource Usage:"
ps aux | grep "uvicorn main:app" | grep -v grep | awk '{print "CPU: "$3"% | Memory: "$4"% | PID: "$2}'
echo ""

# Recent logs
echo "📝 Recent Logs (last 10 lines):"
journalctl -u "$APP_NAME" -n 10 --no-pager
echo ""

# Health check
echo "🏥 Health Check:"
curl -s http://localhost:8000/health | python3 -m json.tool || echo "Health check failed"
echo ""

# Active connections
echo "🌐 Nginx Connections:"
ss -tunap | grep :443 | wc -l
echo " active HTTPS connections"
EOF

chmod +x monitor.sh

####################################
# 7. Backup Script
####################################
echo "💾 Creating backup script..."
cat > backup.sh <<'EOF'
#!/bin/bash
set -e

APP_NAME="api-gateway"
APP_DIR="/opt/${APP_NAME}"
BACKUP_DIR="/backup/${APP_NAME}"
DATE=$(date +%Y%m%d_%H%M%S)

echo "📦 Creating backup..."

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup .env file
cp "$APP_DIR/.env" "$BACKUP_DIR/.env.$DATE"

# Backup logs
tar -czf "$BACKUP_DIR/logs.$DATE.tar.gz" /var/log/"$APP_NAME"/ 2>/dev/null || true

# Keep only last 7 days of backups
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +7 -delete
find "$BACKUP_DIR" -name ".env.*" -mtime +7 -delete

echo "✓ Backup completed: $BACKUP_DIR"
ls -lh "$BACKUP_DIR" | tail -n 5
EOF

chmod +x backup.sh

####################################
# 8. Health Check Script
####################################
echo "🏥 Creating health check script..."
cat > healthcheck.sh <<'EOF'
#!/bin/bash

# Configuration
GATEWAY_URL="http://localhost:8000"
WEBHOOK_URL=""  # Slack/Discord webhook for alerts

# Function to send alert
send_alert() {
    if [ ! -z "$WEBHOOK_URL" ]; then
        curl -X POST "$WEBHOOK_URL" \
            -H 'Content-Type: application/json' \
            -d "{\"text\": \"⚠️ API Gateway Alert: $1\"}"
    fi
    echo "ALERT: $1"
}

# Check if service is running
if ! systemctl is-active --quiet api-gateway; then
    send_alert "Service is not running!"
    systemctl restart api-gateway
    exit 1
fi

# Check health endpoint
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$GATEWAY_URL/health")

if [ "$HTTP_CODE" != "200" ]; then
    send_alert "Health check failed! HTTP Code: $HTTP_CODE"
    exit 1
fi

# Check response time
RESPONSE_TIME=$(curl -s -o /dev/null -w "%{time_total}" "$GATEWAY_URL/health")
THRESHOLD=5.0

if (( $(echo "$RESPONSE_TIME > $THRESHOLD" | bc -l) )); then
    send_alert "High response time: ${RESPONSE_TIME}s (threshold: ${THRESHOLD}s)"
fi

echo "✓ Health check passed - Response time: ${RESPONSE_TIME}s"
EOF

chmod +x healthcheck.sh

####################################
# 9. Log Rotation
####################################
echo "📋 Creating logrotate configuration..."
cat > logrotate-gateway <<'EOF'
/var/log/api-gateway/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 gateway gateway
    sharedscripts
    postrotate
        systemctl reload api-gateway > /dev/null 2>&1 || true
    endscript
}

/var/log/nginx/gateway-*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        systemctl reload nginx > /dev/null 2>&1 || true
    endscript
}
EOF

####################################
# 10. Docker Deployment (Alternative)
####################################
echo "🐳 Creating Docker deployment..."
cat > docker-deploy.sh <<'EOF'
#!/bin/bash
set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}🐳 Docker Deployment${NC}"

# Configuration
IMAGE_NAME="api-gateway"
CONTAINER_NAME="api-gateway"
PORT=8000

# Build image
echo -e "${YELLOW}Building Docker image...${NC}"
docker build -t "$IMAGE_NAME:latest" .

# Stop and remove old container
echo -e "${YELLOW}Stopping old container...${NC}"
docker stop "$CONTAINER_NAME" 2>/dev/null || true
docker rm "$CONTAINER_NAME" 2>/dev/null || true

# Run new container
echo -e "${YELLOW}Starting new container...${NC}"
docker run -d \
    --name "$CONTAINER_NAME" \
    --restart unless-stopped \
    -p "$PORT:8000" \
    --env-file .env \
    -v /var/log/api-gateway:/app/logs \
    "$IMAGE_NAME:latest"

# Wait and check
sleep 3
if docker ps | grep -q "$CONTAINER_NAME"; then
    echo -e "${GREEN}✓ Container is running${NC}"
    docker logs "$CONTAINER_NAME" --tail 20
else
    echo -e "${RED}✗ Container failed to start${NC}"
    docker logs "$CONTAINER_NAME"
    exit 1
fi

echo ""
echo -e "${GREEN}Access: http://localhost:$PORT${NC}"
EOF

chmod +x docker-deploy.sh

####################################
# 11. Complete README
####################################
cat > README-DEPLOYMENT.md <<'EOF'
# API Gateway Deployment Guide

Complete guide for deploying API Gateway to production servers.

## 📋 Prerequisites

- Ubuntu 20.04/22.04 or Debian 11/12
- Root or sudo access
- Domain name (optional, for SSL)
- 2GB RAM minimum
- 2 CPU cores minimum

## 🚀 Quick Deployment

### One-Command Deployment
```bash
sudo bash deploy.sh
```

This will:
1. Create application user
2. Install dependencies
3. Clone repository
4. Setup Python environment
5. Configure systemd service
6. Setup Nginx
7. Configure SSL (if domain provided)
8. Start services

## 📦 Manual Deployment

### 1. Prepare Server
```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install dependencies
sudo apt-get install -y python3.11 python3.11-venv nginx git curl
```

### 2. Create Application User
```bash
sudo useradd -r -s /bin/bash -d /opt/api-gateway -m gateway
```

### 3. Clone Repository
```bash
sudo -u gateway git clone <your-repo-url> /opt/api-gateway
```

### 4. Setup Python Environment
```bash
cd /opt/api-gateway
sudo -u gateway python3.11 -m venv venv
sudo -u gateway venv/bin/pip install -r requirements.txt
```

### 5. Configure Environment
```bash
# Create .env file
sudo nano /opt/api-gateway/.env

# Add configuration
APP_NAME=API Gateway
DEBUG=false
SECRET_KEY=<generate-random-key>
SERVICE_AUTH_URL=http://your-auth-service:8001
# ... add your services
```

### 6. Setup Systemd Service
```bash
sudo cp deployment/api-gateway.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable api-gateway
sudo systemctl start api-gateway
```

### 7. Setup Nginx
```bash
# Copy Nginx config
sudo cp deployment/nginx-gateway.conf /etc/nginx/sites-available/api-gateway

# Enable site
sudo ln -s /etc/nginx/sites-available/api-gateway /etc/nginx/sites-enabled/

# Test configuration
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
```

### 8. Setup SSL (Let's Encrypt)
```bash
sudo certbot --nginx -d gateway.yourdomain.com
```

## 🔄 Updates

### Update to Latest Version
```bash
sudo bash update.sh
```

### Manual Update
```bash
cd /opt/api-gateway
sudo -u gateway git pull
sudo -u gateway venv/bin/pip install -r requirements.txt
sudo systemctl restart api-gateway
```

### Rollback
```bash
sudo bash rollback.sh
```

## 📊 Monitoring

### Check Status
```bash
# Service status
sudo systemctl status api-gateway

# View logs
sudo journalctl -u api-gateway -f

# Monitor resources
sudo bash monitor.sh
```

### Health Check
```bash
curl http://localhost:8000/health

# Or use monitoring script
bash healthcheck.sh
```

### Setup Automated Health Checks
```bash
# Add to crontab
sudo crontab -e

# Add line:
*/5 * * * * /opt/api-gateway/deployment/healthcheck.sh
```

## 🐳 Docker Deployment

### Build and Run
```bash
# Deploy with Docker
bash docker-deploy.sh

# Or manually
docker build -t api-gateway .
docker run -d --name api-gateway -p 8000:8000 --env-file .env api-gateway
```

### Docker Compose
```bash
docker-compose up -d
```

## 🔧 Maintenance

### Backup
```bash
# Manual backup
sudo bash backup.sh

# Automated backup (add to crontab)
0 2 * * * /opt/api-gateway/deployment/backup.sh
```

### Log Rotation
```bash
# Install logrotate config
sudo cp deployment/logrotate-gateway /etc/logrotate.d/api-gateway
```

### Restart Services
```bash
# Restart gateway
sudo systemctl restart api-gateway

# Restart Nginx
sudo systemctl restart nginx

# Restart both
sudo systemctl restart api-gateway nginx
```

## 🔒 Security Checklist

- [ ] Change default SECRET_KEY
- [ ] Set DEBUG=false in production
- [ ] Configure proper CORS origins
- [ ] Setup firewall (UFW)
- [ ] Enable SSL/TLS
- [ ] Configure rate limiting
- [ ] Use strong passwords
- [ ] Keep system updated
- [ ] Monitor logs regularly
- [ ] Setup automated backups

## 🚨 Troubleshooting

### Service Won't Start
```bash
# Check logs
sudo journalctl -u api-gateway -n 50

# Check if port is in use
sudo netstat -tlnp | grep 8000

# Verify permissions
sudo ls -la /opt/api-gateway
```

### Nginx Errors
```bash
# Test configuration
sudo nginx -t

# Check logs
sudo tail -f /var/log/nginx/error.log
```

### SSL Issues
```bash
# Renew certificate
sudo certbot renew

# Check certificate status
sudo certbot certificates
```

## 📞 Support

For issues:
1. Check logs: `sudo journalctl -u api-gateway -f`
2. Run monitor script: `sudo bash monitor.sh`
3. Verify health: `curl http://localhost:8000/health`

## 📝 Files Overview

```
deployment/
├── api-gateway.service    # Systemd service
├── nginx-gateway.conf     # Nginx configuration
├── deploy.sh             # Deployment script
├── update.sh             # Update script
├── rollback.sh           # Rollback script
├── monitor.sh            # Monitoring script
├── backup.sh             # Backup script
├── healthcheck.sh        # Health check script
├── logrotate-gateway     # Log rotation config
└── docker-deploy.sh      # Docker deployment
```
EOF

####################################
# 12. Quick Start Guide
####################################
cat > QUICKSTART.md <<'EOF'
# Quick Start Deployment

## 🎯 For First-Time Deployment

### Step 1: Prepare Your Server
```bash
# SSH into your server
ssh user@your-server-ip

# Update system
sudo apt-get update && sudo apt-get upgrade -y
```

### Step 2: Upload Deployment Files
```bash
# On your local machine
scp -r deployment/ user@your-server-ip:/tmp/

# On server
sudo mv /tmp/deployment /opt/api-gateway-deployment
```

### Step 3: Run Deployment
```bash
cd /opt/api-gateway-deployment
sudo bash deploy.sh
```

### Step 4: Configure Your Services
```bash
sudo nano /opt/api-gateway/.env

# Edit service URLs:
SERVICE_AUTH_URL=http://your-auth-service:8001
SERVICE_USERS_URL=http://your-user-service:8002
# ... etc
```

### Step 5: Restart and Test
```bash
sudo systemctl restart api-gateway
curl http://localhost:8000/health
```

## ✅ Done!

Your API Gateway is now running at:
- HTTP: http://your-server-ip:8000
- HTTPS: https://your-domain.com (if SSL configured)

## 🔧 Common Commands

```bash
# Check status
sudo systemctl status api-gateway

# View logs
sudo journalctl -u api-gateway -f

# Restart
sudo systemctl restart api-gateway

# Update
sudo bash /opt/api-gateway-deployment/update.sh
```
EOF

echo ""
echo "✅ Deployment scripts created!"
echo ""
echo "📁 Created files:"
echo "  deployment/"
echo "  ├── deploy.sh              # Main deployment script"
echo "  ├── update.sh              # Update application"
echo "  ├── rollback.sh            # Rollback changes"
echo "  ├── monitor.sh             # Monitor status"
echo "  ├── backup.sh              # Backup configuration"
echo "  ├── healthcheck.sh         # Health monitoring"
echo "  ├── docker-deploy.