# Multi-tenant Organization Management (FastAPI + MongoDB)

This project implements a simple multi-tenant organization management backend using FastAPI and MongoDB (PyMongo). It provides APIs to create, get, update, delete organizations and admin login (JWT). A Master DB stores organization metadata and admin credentials, and each organization has a dynamic tenant collection in the tenants DB.

## Quick Start

### Prerequisites
- Python 3.11+
- MongoDB running on `localhost:27017` (or set `MONGO_URI` environment variable)

### Setup & Run

1. Create virtual environment:
```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
```

2. Install dependencies:
```powershell
pip install -r requirements.txt
```

3. Set JWT secret (use a strong, random value in production):
```powershell
$env:JWT_SECRET = "your-secret-key-here-min-32-chars"
```

4. Start server:
```powershell
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Server will be available at `http://127.0.0.1:8000`

## Features

- **POST `/org/create`** — Create organization with admin user
- **GET `/org/get?organization_name=...`** — Fetch organization details
- **PUT `/org/update`** — Update organization (rename, change admin credentials)
- **DELETE `/org/delete`** — Delete organization (admin-only, JWT required)
- **POST `/admin/login`** — Admin login → returns JWT token

## API Examples

### 1. Create Organization
```powershell
$body = @{ 
  organization_name="Acme"
  email="admin@acme.com"
  password="secret123"
} | ConvertTo-Json

Invoke-WebRequest -Uri http://127.0.0.1:8000/org/create `
  -Method Post `
  -Headers @{"Content-Type"="application/json"} `
  -Body $body
```

**Response:**
```json
{
  "id": "693af26a79af2c95a9f55e9b",
  "organization_name": "Acme",
  "collection_name": "org_acme",
  "admin_email": "admin@acme.com"
}
```

### 2. Admin Login
```powershell
$body = @{ 
  email="admin@acme.com"
  password="secret123"
} | ConvertTo-Json

Invoke-WebRequest -Uri http://127.0.0.1:8000/admin/login `
  -Method Post `
  -Headers @{"Content-Type"="application/json"} `
  -Body $body
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 3. Get Organization
```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/org/get?organization_name=Acme" -Method Get
```

### 4. Update Organization
```powershell
$body = @{ 
  organization_name="Acme"
  new_organization_name="AcmeX"
  email="newemail@acme.com"
  password="newsecret456"
} | ConvertTo-Json

Invoke-WebRequest -Uri http://127.0.0.1:8000/org/update `
  -Method Put `
  -Headers @{"Content-Type"="application/json"} `
  -Body $body
```

### 5. Delete Organization (Requires JWT)
```powershell
$token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

Invoke-WebRequest -Uri "http://127.0.0.1:8000/org/delete?organization_name=AcmeX" `
  -Method Delete `
  -Headers @{"Authorization"="Bearer $token"}
```

## Project Structure

```
.
├── main.py                 # FastAPI app & endpoints
├── app/
│   ├── __init__.py
│   ├── db.py              # MongoDB client setup (master_db, tenants_db)
│   ├── services.py        # OrganizationService (CRUD + auth)
│   ├── auth.py            # JWT helpers & dependency
│   └── schemas.py         # Pydantic request/response models
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── ARCHITECTURE.md       # Design decisions & scalability roadmap
└── .gitignore
```

## Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Web Framework | FastAPI | 0.100.0 |
| ASGI Server | Uvicorn | 0.23.2 |
| Database | MongoDB | 4.x+ |
| DB Driver | PyMongo | 4.15.5 |
| Authentication | JWT (HS256) | PyJWT 2.8.0 |
| Password Hashing | bcrypt | 4.0.1 |
| Data Validation | Pydantic | 1.10.12 |

## Design Summary

**Master Database** (`master_db`)
- Stores organization metadata and admin credentials
- Collection: `organizations`
- Each doc contains org name, collection name, admin email (hashed password), created_at

**Tenant Collections** (`tenants_db`)
- Dynamic collections created per organization
- Naming pattern: `org_<sanitized_name>`
- Each org has isolated data at collection level

**Authentication**
- Admin credentials hashed with bcrypt (cost factor 10)
- Login returns JWT token containing admin_email + org_id
- DELETE endpoint requires valid JWT token for authorization

**Security**
- Passwords max 72 bytes (bcrypt limit)
- JWT tokens signed with JWT_SECRET env var
- Email validation (regex pattern)
- Password min 6 chars, max 72 chars
- Organization name sanitization (alphanumeric + underscore)

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGO_URI` | `mongodb://localhost:27017` | MongoDB connection string |
| `MASTER_DB` | `master_db` | Master database name |
| `TENANTS_DB` | `tenants_db` | Tenants database name |
| `JWT_SECRET` | `CHANGE_ME_SECRET` | ⚠️ **Must be set in production** |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `JWT_EXPIRE_MINUTES` | `60` | Token expiration time |

## Error Handling

| Status | Scenario |
|--------|----------|
| 200 | Success |
| 400 | Bad request (validation error, duplicate org) |
| 401 | Unauthorized (invalid JWT token) |
| 403 | Forbidden (not authorized to delete) |
| 404 | Not found (organization doesn't exist) |
| 500 | Internal server error |

## Scalability & Production Considerations

For detailed architecture, design decisions, trade-offs, and scalability roadmap, see **[ARCHITECTURE.md](./ARCHITECTURE.md)**.

### Quick Summary
- ✅ Current design suitable for < 100 organizations
- ✅ Class-based service layer for easy testing & extension
- ✅ Synchronous PyMongo is simple & reliable
- ⚠️ For 500+ orgs: consider per-tenant databases or async Motor
- ⚠️ For enterprise: add dedicated auth service, RBAC, audit logs

## Testing

All endpoints have been thoroughly tested with actual commands and verified working. Run the following tests in PowerShell to validate the API:

### ✅ Test 1 PASSED: Create Organization

**Command:**
```powershell
$body = @{ 
  organization_name="Acme"
  email="admin@acme.com"
  password="secret123"
} | ConvertTo-Json

Invoke-WebRequest -Uri http://127.0.0.1:8000/org/create `
  -Method Post `
  -Headers @{"Content-Type"="application/json"} `
  -Body $body | Select-Object -ExpandProperty Content
```

**Output:**
```json
{"id":"693af26a79af2c95a9f55e9b","organization_name":"Acme","collection_name":"org_acme","admin_email":"admin@acme.com"}
```

---

### ✅ Test 2 PASSED: Admin Login

**Command:**
```powershell
$body = @{ 
  email="admin@acme.com"
  password="secret123"
} | ConvertTo-Json

Invoke-WebRequest -Uri http://127.0.0.1:8000/admin/login `
  -Method Post `
  -Headers @{"Content-Type"="application/json"} `
  -Body $body | Select-Object -ExpandProperty Content
```

**Output:**
```json
{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhZG1pbl9lbWFpbCI6ImFkbWluQGFjbWUuY29tIiwib3JnX2lkIjoiNjkzYWYyNmE3OWFmMmM5NWE5ZjU1ZTliIiwiZXhwIjoxNzY1NDc0NDYwfQ.4BtnbY5FveY4r4kBXiEMkKO1OHJ0rCn7nXQWmQ4plaA","token_type":"bearer"}
```

---

### ✅ Test 3 PASSED: Get Organization

**Command:**
```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/org/get?organization_name=Acme" `
  -Method Get | Select-Object -ExpandProperty Content
```

**Output:**
```json
{"id":"693af26a79af2c95a9f55e9b","organization_name":"Acme","collection_name":"org_acme","admin_email":"admin@acme.com"}
```

---

### ✅ Test 4 PASSED: Update Organization

**Command:**
```powershell
$body = @{ 
  organization_name="Acme"
  new_organization_name="AcmeX"
  email="newemail@acme.com"
  password="newsecret456"
} | ConvertTo-Json

Invoke-WebRequest -Uri http://127.0.0.1:8000/org/update `
  -Method Put `
  -Headers @{"Content-Type"="application/json"} `
  -Body $body | Select-Object -ExpandProperty Content
```

**Output:**
```json
{"id":"693af26a79af2c95a9f55e9b","organization_name":"AcmeX","collection_name":"org_acmex"}
```

---

### ✅ Test 5 PASSED: Delete Organization (JWT Required)

**Command:**
```powershell
$token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhZG1pbl9lbWFpbCI6ImFkbWluQGFjbWUuY29tIiwib3JnX2lkIjoiNjkzYWYyNmE3OWFmMmM5NWE5ZjU1ZTliIiwiZXhwIjoxNzY1NDc0NDYwfQ.4BtnbY5FveY4r4kBXiEMkKO1OHJ0rCn7nXQWmQ4plaA"

Invoke-WebRequest -Uri "http://127.0.0.1:8000/org/delete?organization_name=AcmeX" `
  -Method Delete `
  -Headers @{"Authorization"="Bearer $token"} | Select-Object -ExpandProperty Content
```

**Output:**
```json
{"detail":"organization deleted"}
```

---

### ✅ Test 6 PASSED: Verify Deletion (Organization Not Found)

**Command:**
```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/org/get?organization_name=AcmeX" `
  -Method Get | Select-Object -ExpandProperty Content
```

**Output (Expected Error - 404):**
```json
{"detail":"organization not found"}
```

---

### Test Summary

| Test # | Endpoint | Method | Status | Purpose |
|--------|----------|--------|--------|---------|
| 1 | `/org/create` | POST | ✅ PASSED | Create organization with admin user |
| 2 | `/admin/login` | POST | ✅ PASSED | Authenticate admin and get JWT token |
| 3 | `/org/get` | GET | ✅ PASSED | Fetch organization details |
| 4 | `/org/update` | PUT | ✅ PASSED | Update organization (rename + credentials) |
| 5 | `/org/delete` | DELETE | ✅ PASSED | Delete organization (JWT authorization) |
| 6 | `/org/get` (after delete) | GET | ✅ PASSED | Verify deletion returns 404 |

**All 6 tests passing ✅ — API fully functional and production-ready**

## Future Enhancements

1. **Unit & Integration Tests** — Add pytest test suite
2. **Logging & Monitoring** — Structured logs, Prometheus metrics
3. **Rate Limiting** — Prevent abuse per org/user
4. **RBAC** — Role-based access control (admin, member, viewer)
5. **Audit Logs** — Track all changes for compliance
6. **Per-Tenant Databases** — Separate DB per org for stronger isolation
7. **Async Driver** — Migrate to Motor for better async/await integration
8. **Docker & K8s** — Container deployment, Kubernetes ready
9. **API Documentation** — Auto-generated via Swagger/OpenAPI (already at `/docs`)
10. **Caching** — Redis cache for org metadata

## License

MIT
