# Architecture & Design Overview

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FastAPI Application                         │
│  (main.py - REST API Layer)                                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │ POST /org    │  │ GET /org     │  │ PUT /org     │              │
│  │ /create      │  │ /get         │  │ /update      │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐                               │
│  │ DELETE /org  │  │ POST /admin   │                               │
│  │ /delete      │  │ /login        │                               │
│  └──────────────┘  └──────────────┘                               │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
                              ↓ (run_in_threadpool)
┌─────────────────────────────────────────────────────────────────────┐
│                   Service Layer (Sync)                              │
│  (app/services.py - OrganizationService)                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │ OrganizationService (Class-based)                           │  │
│  │                                                              │  │
│  │ • create_organization(name, email, password)               │  │
│  │ • get_organization(name)                                   │  │
│  │ • update_organization(name, new_name, email, password)     │  │
│  │ • delete_organization(name)                                │  │
│  │ • authenticate_admin(email, password)                      │  │
│  │                                                              │  │
│  │ + hash_password(password) → bcrypt hash                    │  │
│  │ + verify_password(password, hash) → bool                   │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                      Data Layer                                      │
│  (app/db.py - MongoDB Client)                                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────┐         ┌─────────────────────┐           │
│  │   MASTER_DB         │         │   TENANTS_DB        │           │
│  │  (Organization      │         │  (Tenant Data)      │           │
│  │   Metadata)         │         │                     │           │
│  │                     │         │                     │           │
│  │ Collections:        │         │ Collections:        │           │
│  │ • organizations     │         │ • org_acme          │           │
│  │   - _id             │         │ • org_company1      │           │
│  │   - name            │         │ • org_company2      │           │
│  │   - collection_name │         │ • ...               │           │
│  │   - admin {}        │         │                     │           │
│  │   - created_at      │         │ (Dynamic per org)   │           │
│  │                     │         │                     │           │
│  └─────────────────────┘         └─────────────────────┘           │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    MongoDB Instance                                  │
│                  (localhost:27017)                                   │
└─────────────────────────────────────────────────────────────────────┘
```

## Multi-Tenant Architecture

### Master Database (`master_db`)
- **Purpose**: Centralized store for organization metadata and credentials
- **Collection**: `organizations`
- **Schema**:
  ```json
  {
    "_id": ObjectId,
    "organization_name": "Acme",
    "collection_name": "org_acme",
    "admin": {
      "email": "admin@acme.com",
      "password_hash": "bcrypt_hash_here"
    },
    "connection": {
      "db": "tenants_db"
    },
    "created_at": ISODate
  }
  ```

### Tenants Database (`tenants_db`)
- **Purpose**: Isolated collections for each tenant's application data
- **Collections**: Dynamically created per organization
  - Example: `org_acme`, `org_company1`, `org_company2`, etc.
- **Pattern**: `org_<sanitized_organization_name>`
- **Isolation**: Each organization has its own collection (schema isolation at collection level)

## Authentication Flow

```
User Input (email, password)
           ↓
POST /admin/login
           ↓
OrganizationService.authenticate_admin()
           ↓
   Query master_db.organizations for admin.email
           ↓
   verify_password(input_password, stored_hash)
           ↓
   If valid: generate JWT token
   ├── admin_email
   ├── org_id (ObjectId)
   └── exp (expiration time)
           ↓
Return access_token to client
           ↓
Client uses token in Authorization header: "Bearer <token>"
           ↓
get_current_admin dependency validates token
           ↓
Protected routes (DELETE /org/delete) verify org_id matches
```

## Security Features

1. **Password Hashing**: bcrypt with cost factor 10 (256-bit rounds)
   - Passwords truncated to 72 bytes (bcrypt max)
   - Stored as hash only in master_db
   
2. **JWT Tokens**: HS256 algorithm
   - Signed with JWT_SECRET environment variable
   - Contains admin_email and org_id for authorization
   - Configurable expiration (default 60 minutes)

3. **Authorization**:
   - DELETE endpoint requires valid JWT token
   - Token's org_id must match target organization
   - Prevents cross-tenant deletion

4. **Input Validation**:
   - Email format validation via regex
   - Password length constraints (6-72 bytes)
   - Organization name sanitization (alphanumeric + underscores)

## Design Decisions & Trade-offs

### ✅ Advantages of Current Design

| Aspect | Benefit |
|--------|---------|
| **Synchronous DB** | Simple, no async complexity; PyMongo is battle-tested |
| **Single MongoDB Instance** | Low operational complexity; easy local development |
| **Dynamic Collections** | Flexible tenant isolation; easy to query per-tenant data |
| **JWT Tokens** | Stateless; scales horizontally without session store |
| **Class-based Service** | Modular, testable, follows OOP principles |
| **Pydantic Validation** | Type-safe request/response; automatic OpenAPI docs |

### ⚠️ Trade-offs & Limitations

| Trade-off | Impact | Alternative |
|-----------|--------|------------|
| **Single DB instance** | At scale (1000s of orgs), collection overhead & slower queries | Per-tenant DB or MongoDB cluster |
| **Collection-level isolation** | Shared indexes; one large collection per tenant | Separate database per tenant |
| **Master DB credentials** | Single point of failure for auth | Dedicated auth service (Auth0, Keycloak) |
| **Synchronous I/O** | Thread per request; less efficient than async | Motor + modern Python 3.10+ async |
| **Password in master_db** | Potential compromise exposes all orgs | Separate auth database + hashed creds |

### 🎯 Recommended Improvements for Production

1. **Separate Auth Service**
   - Use Auth0, Keycloak, or custom OAuth2 server
   - Reduces attack surface in main application

2. **Per-Tenant Databases**
   - Each org gets own MongoDB database or cluster
   - Stronger isolation, independent scaling
   - Connection string stored in master_db

3. **Async Implementation**
   - Use Motor + MongoDB async driver (Python 3.10+)
   - Better event loop integration with FastAPI
   - Higher throughput for concurrent requests

4. **Add RBAC & Audit Logs**
   - Role-based access control (admin, member, viewer)
   - Audit trail for compliance (who changed what, when)
   - Helps detect unauthorized access

5. **Connection Pooling & Caching**
   - MongoDB connection pooling (already built-in)
   - Redis cache for frequently accessed org metadata
   - Reduces master_db query load

6. **API Gateway & Rate Limiting**
   - Add Kong, AWS API Gateway, or Traefik
   - Rate limit per org/user to prevent abuse
   - DDoS protection

7. **Monitoring & Alerting**
   - Prometheus metrics (request latency, error rates)
   - Alerting on anomalies (failed logins, deleted orgs)
   - Structured logging (JSON format)

## Scalability Roadmap

### Phase 1: Current (Single MongoDB)
- ✅ Suitable for: < 100 organizations
- ✅ Dev/test environments
- Setup: `python -m venv` + `uvicorn`

### Phase 2: Enhanced Single Instance
- ✅ Add Redis cache layer
- ✅ Implement proper logging & monitoring
- ✅ Add rate limiting
- Suitable for: 100-500 organizations

### Phase 3: Multi-Tier Architecture
- ✅ Per-tenant databases (MongoDB Atlas or self-hosted cluster)
- ✅ Separate auth service
- ✅ Load balancer & multiple app instances
- ✅ Kubernetes deployment
- Suitable for: 500+ organizations

### Phase 4: Enterprise
- ✅ Multi-region replication
- ✅ Advanced RBAC with audit logs
- ✅ Data residency compliance
- ✅ Disaster recovery & backup strategy

## Testing Strategy

### Current Tests (Smoke Tests)
✅ Endpoint functionality (CRUD + auth)
✅ Error handling (404, 400, 401, 403)
✅ JWT token validation
✅ Organization isolation

### Recommended Unit Tests
```python
# test_services.py
- test_create_org_duplicate()
- test_authenticate_admin_invalid_creds()
- test_hash_password_consistency()
- test_sanitize_org_name()

# test_auth.py
- test_jwt_token_generation()
- test_jwt_token_expiration()
- test_jwt_decode_invalid_signature()
```

### Recommended Integration Tests
```python
# test_endpoints.py
- test_create_and_get_org()
- test_update_org_rename()
- test_delete_org_unauthorized()
- test_login_and_delete_workflow()
```

## Deployment

### Local Development
```bash
python -m venv .venv
source .venv/bin/activate  # or .\\.venv\\Scripts\\Activate.ps1 on Windows
pip install -r requirements.txt
export JWT_SECRET="dev-secret-key"
export MONGO_URI="mongodb://localhost:27017"
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Production (with gunicorn + nginx)
```bash
# gunicorn (sync WSGI server works with synchronous PyMongo)
gunicorn -w 4 -b 0.0.0.0:8000 --timeout 60 main:app

# or uvicorn with workers
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker Deployment
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Conclusion

This architecture balances **simplicity, modularity, and scalability** for a multi-tenant SaaS backend:
- ✅ Clean, class-based service layer
- ✅ Straightforward JWT authentication
- ✅ MongoDB's flexible schema ideal for multi-tenant data
- ✅ Easy to enhance with caching, auth services, and per-tenant DBs as you scale

The design is suitable for MVP and small-to-medium deployments, with a clear path to enterprise-grade systems.
