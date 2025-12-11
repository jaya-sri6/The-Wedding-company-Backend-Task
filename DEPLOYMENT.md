# Deployment Guide

## Local Development

### Quick Start
```powershell
# 1. Clone/navigate to project
cd "Wedding company Backend Task"

# 2. Create virtual environment
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Ensure MongoDB is running
# On Windows, if MongoDB is installed: mongod
# Or use MongoDB Atlas (cloud): set MONGO_URI

# 5. Set environment variables
$env:JWT_SECRET = "your-strong-secret-key-min-32-chars"
$env:MONGO_URI = "mongodb://localhost:27017"

# 6. Start server
uvicorn main:app --reload --host 127.0.0.1 --port 8000

# Access API at http://127.0.0.1:8000
# Swagger docs at http://127.0.0.1:8000/docs
# ReDoc at http://127.0.0.1:8000/redoc
```

## Production Deployment

### Option 1: Gunicorn + Nginx (Recommended for Linux)

**Install Gunicorn:**
```bash
pip install gunicorn
```

**Run with Gunicorn:**
```bash
# 4 worker processes (adjust based on CPU cores)
gunicorn -w 4 -b 0.0.0.0:8000 --timeout 60 --access-logfile - main:app
```

**Nginx Configuration Example:**
```nginx
upstream app_server {
    server 127.0.0.1:8000 fail_timeout=0;
}

server {
    listen 80;
    server_name api.example.com;

    client_max_body_size 10M;

    location / {
        proxy_pass http://app_server;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Option 2: Uvicorn Multi-Worker (Recommended for Docker)

```bash
# Run with multiple workers
uvicorn main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --loop uvloop \
  --log-level info
```

### Option 3: Docker Container

**Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/docs')"

# Run app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Build & Run Docker:**
```bash
# Build image
docker build -t org-manager-api:1.0 .

# Run container
docker run \
  -p 8000:8000 \
  -e JWT_SECRET="your-secret-key" \
  -e MONGO_URI="mongodb://host.docker.internal:27017" \
  org-manager-api:1.0

# Or use docker-compose (see docker-compose.yml below)
```

**docker-compose.yml:**
```yaml
version: '3.9'

services:
  mongodb:
    image: mongo:6.0
    container_name: org-manager-mongo
    ports:
      - "27017:27017"
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: password
    volumes:
      - mongodb_data:/data/db
    healthcheck:
      test: echo 'db.runCommand("ping").ok' | mongosh localhost:27017/test --quiet
      interval: 10s
      timeout: 5s
      retries: 5

  api:
    build: .
    container_name: org-manager-api
    ports:
      - "8000:8000"
    environment:
      JWT_SECRET: ${JWT_SECRET:-your-secret-key}
      MONGO_URI: mongodb://admin:password@mongodb:27017/
      MASTER_DB: master_db
      TENANTS_DB: tenants_db
      LOG_LEVEL: info
    depends_on:
      mongodb:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/docs"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  mongodb_data:

networks:
  default:
    name: org-manager-network
```

**Run with Docker Compose:**
```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f api

# Stop services
docker-compose down
```

### Option 4: Kubernetes Deployment

**k8s-deployment.yaml:**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: org-manager-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: org-manager-api
  template:
    metadata:
      labels:
        app: org-manager-api
    spec:
      containers:
      - name: api
        image: org-manager-api:1.0
        ports:
        - containerPort: 8000
        env:
        - name: JWT_SECRET
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: jwt-secret
        - name: MONGO_URI
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: mongo-uri
        livenessProbe:
          httpGet:
            path: /docs
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /docs
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"

---
apiVersion: v1
kind: Service
metadata:
  name: org-manager-api-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
  selector:
    app: org-manager-api

---
apiVersion: v1
kind: Secret
metadata:
  name: api-secrets
type: Opaque
stringData:
  jwt-secret: "your-production-secret-key-here"
  mongo-uri: "mongodb://user:password@mongo-host:27017/"
```

**Deploy to Kubernetes:**
```bash
# Apply manifests
kubectl apply -f k8s-deployment.yaml

# Check status
kubectl get deployments
kubectl get pods
kubectl get svc

# View logs
kubectl logs -f deployment/org-manager-api

# Scale to 5 replicas
kubectl scale deployment/org-manager-api --replicas=5
```

## Environment Variables (Production)

| Variable | Example | Notes |
|----------|---------|-------|
| `JWT_SECRET` | `"abcd1234..."` | **Required**. Use `openssl rand -hex 32` to generate |
| `MONGO_URI` | `mongodb://user:pass@cluster.mongodb.net/` | MongoDB Atlas or self-hosted |
| `MASTER_DB` | `master_db` | Master database name |
| `TENANTS_DB` | `tenants_db` | Tenants database name |
| `JWT_ALGORITHM` | `HS256` | Keep default |
| `JWT_EXPIRE_MINUTES` | `60` | Token expiration in minutes |
| `LOG_LEVEL` | `info` | debug, info, warning, error |

## SSL/TLS Configuration

### Let's Encrypt with Nginx
```bash
# Install Certbot
sudo apt-get install certbot python3-certbot-nginx

# Get certificate
sudo certbot certonly --nginx -d api.example.com

# Nginx config with SSL
server {
    listen 443 ssl http2;
    server_name api.example.com;

    ssl_certificate /etc/letsencrypt/live/api.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.example.com/privkey.pem;

    # ... rest of config
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name api.example.com;
    return 301 https://$server_name$request_uri;
}
```

## Monitoring & Logging

### Structured Logging Setup
```python
# Add to main.py
import logging
import json

# Configure JSON logging
logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "pythonjsonlogger.jsonlogger.JsonFormatter",
            "format": "%(timestamp)s %(level)s %(name)s %(message)s"
        }
    },
    "handlers": {
        "default": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
    },
    "loggers": {
        "uvicorn.access": {
            "handlers": ["default"],
            "level": "INFO",
        }
    }
})
```

### Prometheus Metrics
```bash
pip install prometheus-client
```

```python
# Add to main.py
from prometheus_client import Counter, Histogram, generate_latest

request_count = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint'])
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration')

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    request_count.labels(method=request.method, endpoint=request.url.path).inc()
    # ... timing logic
    return response

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

## Health Checks

Add health check endpoint for monitoring:
```python
@app.get("/health")
async def health_check():
    try:
        # Test MongoDB connection
        await run_in_threadpool(master_db.command, "ping")
        return {"status": "healthy", "timestamp": datetime.utcnow()}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}, 503
```

## Backup Strategy

### MongoDB Backup
```bash
# Backup all databases
mongodump --uri="mongodb://user:password@localhost:27017/" --out=/backups/mongo

# Restore from backup
mongorestore --uri="mongodb://user:password@localhost:27017/" /backups/mongo

# Scheduled backup (cron job)
0 2 * * * /usr/bin/mongodump --uri="mongodb://..." --out=/backups/mongo-$(date +\%Y\%m\%d)
```

## Security Checklist

- [ ] Set strong `JWT_SECRET` (min 32 chars, random)
- [ ] Enable MongoDB authentication
- [ ] Use HTTPS/TLS in production
- [ ] Set `CORS` headers if needed
- [ ] Add rate limiting
- [ ] Enable request logging & monitoring
- [ ] Set resource limits (CPU, memory)
- [ ] Regular security updates (`pip install --upgrade -r requirements.txt`)
- [ ] Implement API key rotation schedule
- [ ] Use environment variables for secrets (never commit to git)

## Troubleshooting

### MongoDB Connection Issues
```python
# Test connection
from pymongo import MongoClient
client = MongoClient("mongodb://localhost:27017")
print(client.server_info())
```

### JWT Token Issues
```python
# Decode & inspect token
import jwt
token = "your-token-here"
payload = jwt.decode(token, "JWT_SECRET", algorithms=["HS256"])
print(payload)
```

### High Memory Usage
- Reduce worker count: `--workers 2`
- Enable uvloop: `--loop uvloop`
- Monitor with `top` or container dashboards

## Support & Monitoring

- **Logs**: Check uvicorn logs for errors
- **Metrics**: Expose `/metrics` endpoint for Prometheus
- **Health**: Use `/health` endpoint for load balancer checks
- **Docs**: Swagger at `/docs`, ReDoc at `/redoc`
