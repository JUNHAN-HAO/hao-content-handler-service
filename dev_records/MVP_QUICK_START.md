# MVP Development Quick Start

**This file is your MVP starting point.**

Read this first, then follow the roadmap in `mvp_kickoff_guide.md`.

---

## 30-Second Summary

The PoC is working. Three core endpoints proven:
- Health check: `GET /`
- Render: `POST /v1/render`
- Download: `GET /v1/download/{filename}`

Now build MVP by adding:
1. Database (Postgres) with schema
2. Authentication (JWT)
3. Template management API
4. Multiple export formats (DOCX, PDF)
5. Async task queue (Celery)
6. Search and access control

Timeline: **6 weeks, 1 backend + 1 QA + 1 DevOps**

---

## Start Here (Day 1)

### 1. Setup
```bash
cd /Users/irenezuo/hao-content-handler-service

# Ensure PoC is still working
docker compose -f docker/docker-compose.yml up -d
curl http://localhost:8000/  # Should return {"status":"ok"}

# If it fails, check logs
docker compose -f docker/docker-compose.yml logs api
```

### 2. Read Documentation
**Read in this order** (30 minutes total):
1. `dev_records/PROJECT_SUMMARY.md` — Overview (you are here)
2. `prd/module_summary.md` — What needs to be built
3. `dev_records/mvp_kickoff_guide.md` — How to build it (week-by-week)
4. `prd/tech_selection.md` — Why these technologies

### 3. First Task: Database Schema
Open `dev_records/mvp_kickoff_guide.md` and jump to **Week 1: Foundation**.

---

## MVP Phase Checklist

### Week 1-2: Database & Auth
```
[ ] Install: pip install sqlalchemy alembic
[ ] Create: src/doc_handler/db/models.py
[ ] Create: src/doc_handler/core/security.py
[ ] Create: API endpoints for user login/registration
[ ] Create: Alembic migration
[ ] Test: User creation, login, token generation
```

### Week 2-3: Template Management
```
[ ] API endpoints: POST /templates, GET /templates, PUT /templates/{id}
[ ] File upload handling (multipart)
[ ] Template versioning logic
[ ] Store templates in DB
[ ] Test: Upload → list → update → version history
```

### Week 3-4: Enhanced Rendering
```
[ ] DOCX template support (python-docx)
[ ] HTML→PDF export (WeasyPrint)
[ ] Update render endpoint: accept output_format parameter
[ ] Store files in S3/MinIO
[ ] Store document metadata in DB
[ ] Test: Render DOCX, render PDF, verify outputs
```

### Week 4-5: Advanced Features
```
[ ] Celery + Redis setup in docker-compose
[ ] Async render tasks
[ ] Task status tracking API
[ ] Document search (metadata queries)
[ ] RBAC (role-based access control)
[ ] Test: Async rendering, search, permissions
```

### Week 5-6: Testing & Deployment
```
[ ] Unit tests (target 80% coverage)
[ ] Integration tests (end-to-end flows)
[ ] Performance benchmark (100-page doc)
[ ] API documentation (Swagger)
[ ] Deployment guide
[ ] Final QA pass
```

---

## Key Files (MVP Development)

### Read First
- `dev_records/mvp_kickoff_guide.md` — Your development bible
- `prd/module_summary.md` — What users need
- `prd/tech_selection.md` — Why these technologies

### Reference During Development
- `src/doc_handler/api/main.py` — Study PoC patterns
- `docker/docker-compose.yml` — Dev environment
- `prd/project_structure.md` — Architecture

### Update as You Go
- `dev_records/` — Add weekly progress notes, blockers, solutions
- `prd/requirements.txt` — Add new dependencies as needed

---

## Critical Commands

### Start Development
```bash
cd docker
docker compose up -d
```

### Run Tests
```bash
pytest src/doc_handler/tests/ -v
```

### Database Migrations
```bash
alembic revision --autogenerate -m "Description"
alembic upgrade head
```

### Check API Health
```bash
curl http://localhost:8000/
```

### View Logs
```bash
docker compose logs -f api
```

### Stop Services
```bash
docker compose down
```

---

## Week-by-Week Focus

| Week | Goal | Key Task |
|------|------|----------|
| 1 | Database foundation | Postgres schema + SQLAlchemy models |
| 2 | Authentication | JWT tokens + user endpoints |
| 2-3 | Template API | CRUD endpoints + versioning |
| 3-4 | Multiple formats | DOCX + PDF export |
| 4-5 | Scalability | Celery queue + async rendering |
| 5-6 | Polish | Tests + docs + deployment guide |

---

## Most Important Rules

1. **Update `dev_records/` weekly** with progress, blockers, decisions
2. **Test as you go** — don't save all testing for the end
3. **One feature per PR** — small, reviewable changes
4. **Stick to the checklist** — from `mvp_kickoff_guide.md`
5. **Benchmark performance** — track against targets

---

## If You Get Stuck

### Problem: Docker build fails
→ Use lightweight PoC build: `docker compose build --build-arg REQUIREMENTS_FILE=prd/requirements-poc.txt`

### Problem: Module import errors
→ Ensure `PYTHONPATH=/app/src:$PYTHONPATH` is set in Dockerfile

### Problem: Database migration issues
→ Use Alembic from day 1; never modify schema manually

### Problem: Async rendering is slow
→ Adjust Celery worker pool size; benchmark before/after

### Problem: Lost in the roadmap
→ Open `dev_records/mvp_kickoff_guide.md` — it has everything

---

## Success Looks Like

### End of Week 1
- [ ] Postgres schema created and running
- [ ] User creation endpoint working
- [ ] Login endpoint returns JWT token
- [ ] Unit tests passing

### End of Week 3
- [ ] Templates can be uploaded and listed
- [ ] DOCX rendering working
- [ ] PDF export working
- [ ] Integration tests passing

### End of Week 5
- [ ] Async rendering via Celery
- [ ] Document search working
- [ ] Permissions enforced
- [ ] 80%+ test coverage

### End of Week 6
- [ ] All acceptance criteria met
- [ ] Performance targets hit
- [ ] API documentation complete
- [ ] Ready for production pilot

---

## Resources

### Documentation
- `prd/` — Requirements and specifications
- `dev_records/` — Development guides and tracking
- `src/` — Source code (study patterns)

### External
- FastAPI: https://fastapi.tiangolo.com/
- SQLAlchemy: https://docs.sqlalchemy.org/
- Celery: https://docs.celeryproject.org/
- Docker: https://docs.docker.com/

### Team
- Product Owner: Requirements & prioritization
- Backend Lead: Architecture & database
- QA: Testing & performance
- DevOps: Deployment & monitoring

---

## Next Action

**→ Open `dev_records/mvp_kickoff_guide.md` and start Week 1 tasks**

Do not skip the kickoff guide — it has all the details you need.

---

**You are ready. Go build MVP! 🚀**

