# MVP Development Kickoff Guide

**Phase**: 2 - Minimum Viable Product (MVP)  
**Duration**: 4-6 weeks (estimated)  
**Start Condition**: PoC phase complete and verified ✅  

---

## Goals for MVP Phase

1. **Feature Completeness**: Support templates (HTML + DOCX), metadata storage, and basic access control
2. **Production Ready**: Database-backed, authentication, error handling, logging
3. **Scalable**: Async task queue for rendering, support for concurrent operations
4. **Well-Tested**: Unit tests, integration tests, basic performance benchmarks
5. **Documented**: API docs (OpenAPI), deployment guide, development runbook

---

## Technical Priorities (in order)

### Week 1-2: Foundation
- [ ] Postgres schema design (templates, documents, users, audit_logs)
- [ ] SQLAlchemy models and Alembic migrations
- [ ] Basic auth (JWT token-based)
- [ ] User management endpoints
- [ ] Template management API (CRUD)

### Week 2-3: Rendering Paths
- [ ] DOCX template support (python-docx)
- [ ] HTML→PDF export (WeasyPrint)
- [ ] Enhanced render endpoint (support multiple formats)
- [ ] Metadata storage for each generated document
- [ ] File move to persistent storage (MinIO or S3)

### Week 3-4: Advanced Features
- [ ] Celery + Redis task queue integration
- [ ] Async rendering (background jobs)
- [ ] Task status tracking API
- [ ] Document search (metadata-based queries)
- [ ] Role-based access control (RBAC)

### Week 4-5: Polish & Testing
- [ ] Unit tests (>80% coverage target)
- [ ] Integration tests (end-to-end flows)
- [ ] Performance benchmarking (100-page doc test)
- [ ] Error handling and logging improvements
- [ ] API documentation (Swagger/OpenAPI)

### Week 5-6: Deployment & Documentation
- [ ] Kubernetes manifests (optional, for production)
- [ ] Deployment runbook
- [ ] Database backup strategy
- [ ] Monitoring setup (Prometheus metrics)
- [ ] Final QA and acceptance testing

---

## Directory Structure (New/Updated)

```
src/doc_handler/
├── api/
│   ├── main.py                    # FastAPI app (update with new routes)
│   ├── dependencies.py            # Auth, DB injection
│   └── v1/
│       ├── templates.py           # Template CRUD endpoints
│       ├── documents.py           # Document CRUD endpoints
│       ├── users.py               # User management
│       └── render.py              # Enhanced render endpoints
├── db/
│   ├── __init__.py
│   ├── models.py                  # SQLAlchemy ORM models (NEW)
│   ├── session.py                 # Database session management (NEW)
│   └── migrations/                # Alembic folder (NEW)
├── core/
│   ├── config.py                  # Settings from env vars
│   ├── security.py                # JWT, password hashing (NEW)
│   └── logger.py                  # Structured logging (NEW)
├── renderers/
│   ├── base.py                    # Base renderer class (NEW)
│   ├── html_renderer.py           # Jinja2 renderer (move/refactor from main)
│   ├── docx_renderer.py           # python-docx renderer (NEW)
│   └── pdf_exporter.py            # WeasyPrint/pdfkit (NEW)
├── tasks/
│   ├── __init__.py
│   └── render_tasks.py            # Celery tasks (NEW)
├── storage/
│   ├── __init__.py
│   ├── local.py                   # Local filesystem storage
│   └── s3.py                      # S3/MinIO storage (NEW)
├── utils/
│   ├── validators.py              # Template/data validation (NEW)
│   ├── decorators.py              # Auth decorators (NEW)
│   └── exceptions.py              # Custom exceptions (NEW)
└── __init__.py
```

---

## Database Schema (Alembic Migrations)

### Core Tables

**users**
```sql
CREATE TABLE users (
  id SERIAL PRIMARY KEY,
  email VARCHAR(255) UNIQUE NOT NULL,
  hashed_password VARCHAR(255) NOT NULL,
  role VARCHAR(50) DEFAULT 'user',  -- 'admin', 'user', 'viewer'
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```

**templates**
```sql
CREATE TABLE templates (
  id SERIAL PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  description TEXT,
  content BYTEA NOT NULL,  -- Template file (docx, html, etc.)
  format VARCHAR(50),      -- 'html', 'docx', 'pdf'
  version INT DEFAULT 1,
  created_by INT REFERENCES users(id),
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  is_active BOOLEAN DEFAULT TRUE
);
```

**documents**
```sql
CREATE TABLE documents (
  id SERIAL PRIMARY KEY,
  template_id INT REFERENCES templates(id),
  filename VARCHAR(255) NOT NULL,
  output_format VARCHAR(50),       -- 'html', 'pdf', 'docx'
  storage_path VARCHAR(1024),      -- S3 key or local path
  file_size BIGINT,
  generated_by INT REFERENCES users(id),
  created_at TIMESTAMP DEFAULT NOW(),
  expires_at TIMESTAMP,            -- For temporary documents
  is_encrypted BOOLEAN DEFAULT FALSE
);
```

**audit_logs**
```sql
CREATE TABLE audit_logs (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  action VARCHAR(100),            -- 'render', 'download', 'delete', 'create'
  resource_type VARCHAR(50),       -- 'document', 'template', 'user'
  resource_id INT,
  details JSONB,
  ip_address VARCHAR(50),
  created_at TIMESTAMP DEFAULT NOW()
);
```

---

## API Endpoints (MVP)

### Authentication
```
POST /v1/auth/login          - Get JWT token
POST /v1/auth/refresh        - Refresh token
POST /v1/auth/logout         - Logout
```

### Users (Admin only)
```
POST /v1/users               - Create user
GET /v1/users                - List users
GET /v1/users/{id}           - Get user
PUT /v1/users/{id}           - Update user
DELETE /v1/users/{id}        - Delete user
```

### Templates
```
POST /v1/templates           - Upload template
GET /v1/templates            - List templates (paginated)
GET /v1/templates/{id}       - Get template details
PUT /v1/templates/{id}       - Update template (new version)
DELETE /v1/templates/{id}    - Delete template
GET /v1/templates/{id}/versions - List versions
```

### Documents
```
POST /v1/render              - Render document (async job)
GET /v1/documents            - List documents (search by metadata)
GET /v1/documents/{id}       - Get document metadata
GET /v1/documents/{id}/download - Download document
DELETE /v1/documents/{id}    - Delete document
GET /v1/tasks/{task_id}      - Get render job status
```

---

## Implementation Checklist (Week by Week)

### Week 1: Database & Auth
- [ ] Create `src/doc_handler/db/models.py` with SQLAlchemy models
- [ ] Setup Alembic and generate initial migration
- [ ] Implement JWT auth in `src/doc_handler/core/security.py`
- [ ] Create `src/doc_handler/api/v1/users.py` (user CRUD + login)
- [ ] Add auth dependencies to FastAPI
- [ ] Update docker-compose to initialize Postgres schema

**Testing**:
- [ ] Unit tests for user creation, hashing, token generation
- [ ] Integration test: login → get token → use token in authorized request

### Week 2: Template Management
- [ ] Implement `src/doc_handler/api/v1/templates.py` (template CRUD)
- [ ] Add template versioning logic
- [ ] Implement file upload handling (multipart form data)
- [ ] Add template validation (check format, size limits)
- [ ] Store templates in Postgres BYTEA or S3

**Testing**:
- [ ] Upload template → list templates → download template
- [ ] Version history endpoint test
- [ ] Permission checks (only owner/admin can update)

### Week 3: Enhanced Rendering
- [ ] Refactor `src/doc_handler/renderers/html_renderer.py`
- [ ] Create `src/doc_handler/renderers/docx_renderer.py` (python-docx)
- [ ] Create `src/doc_handler/renderers/pdf_exporter.py` (WeasyPrint)
- [ ] Update render endpoint to accept `output_format` parameter
- [ ] Move generated files to MinIO or S3
- [ ] Store document metadata in DB

**Testing**:
- [ ] Render HTML template → verify output
- [ ] Render DOCX template → verify DOCX output
- [ ] Export HTML to PDF → verify PDF quality
- [ ] Large document rendering (performance test)

### Week 4: Task Queue & Async
- [ ] Setup Celery in docker-compose.yml
- [ ] Create `src/doc_handler/tasks/render_tasks.py`
- [ ] Implement task status tracking API
- [ ] Update render endpoint to return `task_id` immediately
- [ ] Add task retry logic and error handling

**Testing**:
- [ ] Submit render task → poll status endpoint → download when ready
- [ ] Test task timeout and retries
- [ ] Concurrent rendering (load test with 10+ parallel tasks)

### Week 5: Search & RBAC
- [ ] Implement document search (filter by date, template, creator)
- [ ] Add role-based access control checks in endpoints
- [ ] Create audit logging middleware
- [ ] Implement document permissions (owner, shared users)

**Testing**:
- [ ] Search documents by various filters
- [ ] Permission denied test (user tries to access other's document)
- [ ] Audit log verification

### Week 6: Testing & Deployment
- [ ] Write integration tests for all endpoints
- [ ] Performance benchmark (100-page doc generation)
- [ ] Add API documentation (Swagger via FastAPI)
- [ ] Create deployment guide (k8s manifests)
- [ ] Setup Prometheus metrics
- [ ] Final QA pass

---

## Development Environment Setup (for MVP)

### Update docker-compose.yml
```yaml
# Add Celery worker service
celery_worker:
  build:
    context: ..
    dockerfile: docker/Dockerfile.api
  command: celery -A doc_handler.tasks worker --loglevel=info
  environment:
    - DATABASE_URL=postgresql://...
    - CELERY_BROKER_URL=redis://redis:6379/0
    - CELERY_RESULT_BACKEND=redis://redis:6379/1
  depends_on:
    - redis
    - api
```

### Create .env file (for local development)
```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/doc_handler
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=<generate-a-random-secret>
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
```

---

## Testing Strategy

### Unit Tests (Target: 80% coverage)
- Data models (validation, constraints)
- Auth functions (token generation, password hashing)
- Renderers (template substitution, error handling)

### Integration Tests
- User login flow
- Template upload → render → download
- DOCX rendering with embedded images
- PDF export quality checks
- Concurrent render tasks

### Performance Tests
- Single 100-page document: target ≤ 10 seconds
- 100 concurrent render tasks: measure throughput
- Database query performance (search documents)

---

## Monitoring & Observability (MVP)

### Logging
- Structured JSON logs to stdout
- Log levels: DEBUG, INFO, WARNING, ERROR
- Log key events: auth, render, download, errors

### Metrics (Prometheus)
- API response times (histogram)
- Render success/failure rate
- Queue length (Celery tasks pending)
- Document storage size

### Error Tracking
- Sentry (optional) or structured error logs
- Alert on repeated failures

---

## Handoff Criteria (MVP → Production)

- [ ] All acceptance criteria from `prd/module_summary.md` met
- [ ] Test coverage ≥ 80%
- [ ] All integration tests passing
- [ ] Performance benchmarks met (100-page doc ≤ 10s)
- [ ] API documentation complete (Swagger)
- [ ] Deployment guide written
- [ ] Security review done (OWASP top 10)
- [ ] Load test results documented
- [ ] Backup/recovery plan in place

---

## Risk Mitigation Strategy

| Risk | Mitigation | Owner |
|------|-----------|-------|
| Celery complexity | Start simple (Redis broker only), scale later | Backend Lead |
| DOCX rendering issues | Implement both python-docx and fallback to HTML→PDF | Renderer Owner |
| Database schema changes | Use Alembic from day 1; test migrations | DB Owner |
| M1 compatibility | Test all new packages on ARM64 | DevOps |
| Performance regression | Benchmark after each major feature | QA |

---

## Resource Allocation

**Recommended Team**:
- 1 Backend Lead (database, auth, API structure)
- 1 Renderer Specialist (template rendering, PDF export)
- 1 DevOps/QA (testing, deployment, monitoring)
- 1 Product Owner (requirements, prioritization)

**Estimated Effort**: 4-6 weeks (1 FTE backend + 0.5 FTE QA)

---

## Success Metrics

1. ✅ All endpoints tested and documented
2. ✅ Database schema implemented and migrated
3. ✅ Authentication and authorization working
4. ✅ Multiple render formats (HTML, DOCX, PDF) supported
5. ✅ Async rendering via Celery working
6. ✅ Performance targets met
7. ✅ 80%+ test coverage
8. ✅ Deployment guide complete
9. ✅ Ready for production pilot

---

**Next Action**: Review this guide with the team, confirm resource allocation, and start Week 1 tasks.

