# Code Examples & Quick Reference

## File Structure Reference

```
Wedding company Backend Task/
├── main.py                    (FastAPI app, 68 lines)
├── app/
│   ├── __init__.py
│   ├── db.py                  (MongoDB setup, 24 lines)
│   ├── services.py            (OrganizationService, 110 lines)
│   ├── auth.py               (JWT helpers, 31 lines)
│   └── schemas.py            (Pydantic models, 45 lines)
├── requirements.txt           (Dependencies)
├── README.md                  (Quick start & API docs)
├── ARCHITECTURE.md           (Design & scalability)
├── DEPLOYMENT.md             (Production guide)
├── PROJECT_SUMMARY.md        (Completion summary)
└── .gitignore
```

## Code Snippets

### 1. Create Organization

**Request:**
```bash
curl -X POST http://127.0.0.1:8000/org/create \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "Acme Corp",
    "email": "admin@acme.com",
    "password": "SecurePass123"
  }'
```

**Response (200):**
```json
{
  "id": "693af26a79af2c95a9f55e9b",
  "organization_name": "Acme Corp",
  "collection_name": "org_acme_corp",
  "admin_email": "admin@acme.com"
}
```

**Error Responses:**
```json
// 400: Organization already exists
{"detail":"organization already exists"}

// 400: Invalid email
{"detail":"invalid email format"}

// 400: Password too short
{"detail":"ensure this value has at least 6 characters"}
```

### 2. Admin Login

**Request:**
```bash
curl -X POST http://127.0.0.1:8000/admin/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@acme.com",
    "password": "SecurePass123"
  }'
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhZG1pbl9lbWFpbCI6ImFkbWluQGFjbWUuY29tIiwib3JnX2lkIjoiNjkzYWYyNmE3OWFmMmM5NWE5ZjU1ZTliIiwiZXhwIjoxNzY1NDc0NDYwfQ.4BtnbY5FveY4r4kBXiEMkKO1OHJ0rCn7nXQWmQ4plaA",
  "token_type": "bearer"
}
```

**Error Responses:**
```json
// 401: Invalid credentials
{"detail":"invalid credentials"}
```

### 3. Get Organization

**Request:**
```bash
curl -X GET "http://127.0.0.1:8000/org/get?organization_name=Acme%20Corp"
```

**Response (200):**
```json
{
  "id": "693af26a79af2c95a9f55e9b",
  "organization_name": "Acme Corp",
  "collection_name": "org_acme_corp",
  "admin_email": "admin@acme.com"
}
```

**Error Responses:**
```json
// 404: Organization not found
{"detail":"organization not found"}
```

### 4. Update Organization

**Request:**
```bash
curl -X PUT http://127.0.0.1:8000/org/update \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "Acme Corp",
    "new_organization_name": "Acme Global",
    "email": "newemail@acme.com",
    "password": "NewPass456"
  }'
```

**Response (200):**
```json
{
  "id": "693af26a79af2c95a9f55e9b",
  "organization_name": "Acme Global",
  "collection_name": "org_acme_global"
}
```

**Note**: 
- `new_organization_name`, `email`, and `password` are all optional
- If `new_organization_name` provided, data migrates to new collection
- If `email` provided, admin email updates
- If `password` provided, password hash updates

### 5. Delete Organization

**Request (with JWT):**
```bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

curl -X DELETE "http://127.0.0.1:8000/org/delete?organization_name=Acme%20Global" \
  -H "Authorization: Bearer $TOKEN"
```

**Response (200):**
```json
{"detail":"organization deleted"}
```

**Error Responses:**
```json
// 404: Organization not found
{"detail":"organization not found"}

// 403: Not authorized to delete
{"detail":"not authorized to delete this organization"}

// 401: Invalid/expired token
{"detail":"Invalid token"}
```

## Service Layer Usage

### OrganizationService Class

```python
from app.db import master_db
from app.services import OrganizationService

# Initialize service
org_service = OrganizationService(master_db["organizations"])

# Create organization
org = org_service.create_organization(
    organization_name="Acme",
    email="admin@acme.com",
    password="secret123"
)
print(org["_id"])  # MongoDB ObjectId

# Get organization
org = org_service.get_organization("Acme")
if org:
    print(org["collection_name"])  # "org_acme"

# Authenticate admin
org = org_service.authenticate_admin("admin@acme.com", "secret123")
if org:
    print(f"Logged in as {org['admin']['email']}")

# Update organization
updated_org = org_service.update_organization(
    "Acme",
    new_organization_name="AcmeX",
    email="newemail@acme.com",
    password="newsecret"
)

# Delete organization
success = org_service.delete_organization("AcmeX")
if success:
    print("Organization deleted")
```

## Database Schema

### Master DB: organizations Collection

```json
{
  "_id": ObjectId("693af26a79af2c95a9f55e9b"),
  "organization_name": "Acme Corp",
  "collection_name": "org_acme_corp",
  "admin": {
    "email": "admin@acme.com",
    "password_hash": "$2b$10$K/UVzpuDe3Lxgr9y5zK.s.vE5X.JHGHXzK...."
  },
  "connection": {
    "db": "tenants_db"
  },
  "created_at": ISODate("2025-12-11T10:30:45.123Z")
}
```

### Tenants DB: org_* Collections

Each organization has its own collection (initially empty):
```json
{
  "_id": ObjectId(...),
  // Custom tenant data would go here
  // Example: user profiles, projects, data, etc.
}
```

## JWT Token Structure

**Header:**
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

**Payload:**
```json
{
  "admin_email": "admin@acme.com",
  "org_id": "693af26a79af2c95a9f55e9b",
  "exp": 1765474460
}
```

**How to decode:**
```python
import jwt

token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
secret = "your-jwt-secret"

payload = jwt.decode(token, secret, algorithms=["HS256"])
print(payload)
# Output: {'admin_email': '...', 'org_id': '...', 'exp': ...}
```

## Password Hashing

**Hash a password:**
```python
import bcrypt

password = "MyPassword123"
hashed = bcrypt.hashpw(password[:72].encode(), bcrypt.gensalt(rounds=10))
print(hashed.decode())
# Output: $2b$10$K/UVzpuDe3Lxgr9y5zK.s...
```

**Verify a password:**
```python
import bcrypt

password = "MyPassword123"
hashed = b"$2b$10$K/UVzpuDe3Lxgr9y5zK.s..."

is_valid = bcrypt.checkpw(password[:72].encode(), hashed)
print(is_valid)  # True or False
```

## Testing Endpoints

### PowerShell Script Example

```powershell
# Test Create
$body = @{ 
    organization_name="TestOrg"
    email="test@test.com"
    password="test123"
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri http://127.0.0.1:8000/org/create `
    -Method Post `
    -Headers @{"Content-Type"="application/json"} `
    -Body $body

$org = $response.Content | ConvertFrom-Json
$orgId = $org.id
Write-Host "Created org: $orgId"

# Test Login
$body = @{ 
    email="test@test.com"
    password="test123"
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri http://127.0.0.1:8000/admin/login `
    -Method Post `
    -Headers @{"Content-Type"="application/json"} `
    -Body $body

$login = $response.Content | ConvertFrom-Json
$token = $login.access_token
Write-Host "Token: $token"

# Test Delete
Invoke-WebRequest -Uri "http://127.0.0.1:8000/org/delete?organization_name=TestOrg" `
    -Method Delete `
    -Headers @{"Authorization"="Bearer $token"}

Write-Host "Organization deleted"
```

## Common Tasks

### Add a new organization
```bash
curl -X POST http://127.0.0.1:8000/org/create \
  -H "Content-Type: application/json" \
  -d '{"organization_name":"MyOrg","email":"admin@myorg.com","password":"secure123"}'
```

### List (Query) an organization
```bash
curl "http://127.0.0.1:8000/org/get?organization_name=MyOrg"
```

### Change admin credentials
```bash
curl -X PUT http://127.0.0.1:8000/org/update \
  -H "Content-Type: application/json" \
  -d '{"organization_name":"MyOrg","password":"newpassword"}'
```

### Rename an organization
```bash
curl -X PUT http://127.0.0.1:8000/org/update \
  -H "Content-Type: application/json" \
  -d '{"organization_name":"MyOrg","new_organization_name":"MyOrgNew"}'
```

### Delete an organization
```bash
# First, login to get token
TOKEN=$(curl -X POST http://127.0.0.1:8000/admin/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@myorg.com","password":"secure123"}' | jq -r '.access_token')

# Then delete
curl -X DELETE "http://127.0.0.1:8000/org/delete?organization_name=MyOrg" \
  -H "Authorization: Bearer $TOKEN"
```

## Environment Setup

### Development
```bash
# .env file (not committed to git)
JWT_SECRET=dev-secret-key-change-in-production
MONGO_URI=mongodb://localhost:27017
MASTER_DB=master_db
TENANTS_DB=tenants_db
LOG_LEVEL=debug
```

### Production
```bash
# Set via environment variables (secure)
export JWT_SECRET=$(openssl rand -hex 32)
export MONGO_URI=mongodb+srv://user:pass@cluster.mongodb.net/
export MASTER_DB=master_db
export TENANTS_DB=tenants_db
export LOG_LEVEL=info
```

## Performance Tips

1. **Indexing**: Add indexes on frequently queried fields
   ```python
   master_db["organizations"].create_index("organization_name", unique=True)
   ```

2. **Connection Pooling**: PyMongo handles this automatically

3. **Caching**: Add Redis for org metadata
   ```python
   import redis
   cache = redis.Redis(host='localhost', port=6379)
   org = cache.get(f"org:{org_name}")
   ```

4. **Pagination**: Limit results for GET requests
   ```python
   limit = request.query_params.get("limit", 100)
   skip = request.query_params.get("skip", 0)
   orgs = org_service.list_organizations(limit, skip)
   ```

## Debugging

### Check MongoDB Connection
```python
from app.db import master_db
print(master_db.client.server_info())
```

### Inspect JWT Token
```python
import jwt
from app.auth import JWT_SECRET, JWT_ALGORITHM

token = "your-token-here"
payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
print(payload)
```

### View Raw Request/Response
```bash
# Enable verbose curl
curl -v -X POST http://127.0.0.1:8000/org/create ...

# Or enable uvicorn debug logging
uvicorn main:app --log-level debug
```

## Key Constants

| Constant | Value | Purpose |
|----------|-------|---------|
| `BCRYPT_COST` | 10 | Password hashing rounds (2^10) |
| `JWT_ALGORITHM` | HS256 | Token signing algorithm |
| `JWT_EXPIRE_MINUTES` | 60 | Token expiration time |
| `PASSWORD_MAX_LENGTH` | 72 | bcrypt maximum password length |
| `PASSWORD_MIN_LENGTH` | 6 | Minimum password length |

---

**Need help?** Check the API docs at `http://127.0.0.1:8000/docs`
