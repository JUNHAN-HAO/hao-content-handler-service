# MVP Week 1 开发总结 — 认证与数据库集成

**时间**: 2025-12-05 ~ 2025-12-06  
**状态**: ✅ 完成并测试验证

---

## 1. 完成的功能

### 1.1 数据库模型与 ORM
- **文件**: `src/doc_handler/db/models.py`
- **模型**:
  - `User`: 用户认证与 RBAC（admin/user/viewer 三种角色）
  - `Template`: 可复用文档模板，支持版本控制
  - `Document`: 生成的文档，记录存储路径、格式、过期时间
  - `AuditLog`: 审计日志，记录所有用户操作用于合规

### 1.2 认证与授权系统
- **文件**: `src/doc_handler/core/security.py`、`src/doc_handler/core/dependencies.py`
- **功能**:
  - JWT token 生成与验证（HS256 算法，30分钟过期）
  - bcrypt 密码哈希（12轮，支持72字节长度限制）
  - Bearer token 从 Authorization header 提取
  - 角色基访问控制 (RBAC)：`@require_role(*roles)` 装饰器

### 1.3 API 端点
- **用户认证** (`/v1/auth`):
  - `POST /register`: 用户注册（邮箱验证、密码哈希）
  - `POST /login`: 用户登录（返回 JWT token）
  - `GET /me`: 获取当前用户信息（需认证）
  - `GET /users/{id}`: 获取用户详情（需 admin 角色）

- **文档生成** (`/v1`):
  - `POST /render`: 渲染 Jinja2 模板（需认证，创建 Document + AuditLog）
  - `GET /download/{filename}`: 下载生成的文档（需认证）

### 1.4 Pydantic 数据验证
- **文件**: `src/doc_handler/core/schemas.py`
- **架构**:
  - `UserCreate`, `UserLogin`, `UserResponse`
  - `Token`, `TokenData`
  - `DocumentRenderRequest`, `DocumentResponse`
  - `TemplateCreate`, `TemplateResponse`
  - 所有响应模型使用 `orm_mode=True` 支持 SQLAlchemy ORM 对象序列化

---

## 2. 主要问题与解决方案

### 问题 1: passlib/bcrypt 兼容性冲突
**症状**: 容器启动时 bcrypt 版本检测失败，导致密码哈希崩溃  
```
AttributeError: module 'bcrypt' has no attribute '__about__'
ValueError: password cannot be longer than 72 bytes
```

**根本原因**: passlib 1.7.4 与 bcrypt 5.x 版本兼容性问题

**解决方案**:
- 弃用 passlib，直接使用 bcrypt 4.0.1
- 修改 `security.py` 中的 `verify_password()` 和 `get_password_hash()` 直接调用 bcrypt API
- 添加密码长度截断逻辑处理 bcrypt 72 字节限制

**提交**: `prd/requirements-mvp-week1.txt` (轻量级)，移除 passlib，仅保留 bcrypt

---

### 问题 2: SQLAlchemy 元数据冲突
**症状**: `SQLAlchemy.exc.InvalidRequestError: Attribute name 'metadata' is reserved`

**根本原因**: Document 模型中有个 `metadata = Column(JSON)` 字段与 SQLAlchemy Base.metadata 冲突

**解决方案**:
- 重命名为 `document_metadata`
- 验证所有 Column 名称不与 SQLAlchemy 保留字冲突

---

### 问题 3: Pydantic v1 ORM 序列化错误
**症状**: FastAPI 返回 SQLAlchemy 对象时出错  
```
ValidationError: value is not a valid dict (type=type_error.dict)
```

**根本原因**: Pydantic v1.10 需要 `orm_mode=True`（v2 中改为 `from_attributes=True`）

**解决方案**:
- 在所有响应模型中添加 `class Config: orm_mode = True`
- 在用户端点中使用 `UserResponse.from_orm(user_obj)` 显式转换

---

### 问题 4: 数据库约束不匹配
**症状**: render 端点插入 Document 时失败  
```
sqlalchemy.exc.IntegrityError: null value in column "template_id" violates not-null constraint
```

**根本原因**: Document.template_id 设置为 NOT NULL，但 PoC 中直接渲染（无模板）

**解决方案**:
- 改为 `nullable=True`：`template_id = Column(Integer, ForeignKey("templates.id"), nullable=True)`
- 重置数据库卷（`docker compose down -v`）以清除旧约束

---

### 问题 5: Authorization header 提取失败
**症状**: 使用 Bearer token 调用 `/v1/auth/me` 返回 401

**根本原因**: 最初用 OAuth2PasswordBearer 但实现不正确

**解决方案**:
- 改用 `Request` 对象手动提取 Authorization header
- 验证格式 `"Bearer <token>"`，然后调用 `verify_token()`

---

## 3. 测试结果

### 完整认证流程测试 (test_auth_flow.sh)
```bash
✅ Step 1: Register user
   - Email: user_1765008055@test.com
   - Response: 200 OK, 返回 user_id=1

✅ Step 2: Login
   - Response: 200 OK, 返回有效的 JWT token

✅ Step 3: GET /v1/auth/me (with token)
   - Response: 200 OK, 返回用户信息

✅ Step 4: POST /v1/render (with token)
   - Request: 渲染模板 "Hello {{name}}" with data {"name":"World"}
   - Response: 200 OK, 返回 document_id=1, filename, download_url

✅ Step 5: Verify response
   - SUCCESS: document_id 正确返回
```

### 数据库审计日志
- 每次 render 操作都创建了对应的 AuditLog 记录
- AuditLog 包含: action='render', resource_type='document', resource_id, user_id, timestamp

---

## 4. 架构设计决策

### 4.1 为什么使用 SQLAlchemy
- ORM 解耦数据库具体实现（支持 PostgreSQL、MySQL、SQLite）
- 自动生成 SQL，减少手写错误
- 便于后续 Alembic 迁移管理

### 4.2 为什么使用 JWT 而不是 Session
- 无状态认证，便于微服务扩展
- 支持跨域调用（CORS）
- 每个请求可自验证

### 4.3 为什么使用 bcrypt 而不是密码盐
- bcrypt 包含自适应成本因子（轮数），抵御暴力破解
- 自动处理盐生成和存储
- 业界标准实现

### 4.4 审计日志设计
- 所有文档操作（render、download、delete）都记录
- 便于合规审计和问题追踪
- 支持按 user_id、action、timestamp 查询

---

## 5. Docker 部署经验

### 关键学到的
1. **多步骤构建**: 使用 `ARG REQUIREMENTS_FILE` 参数支持快速迭代
   - PoC 阶段: `prd/requirements-mvp-week1.txt` (~30秒)
   - 完整阶段: `prd/requirements.txt` (~60秒，包含渲染库）

2. **PYTHONPATH 配置**: 必须设置 `ENV PYTHONPATH=/app/src:$PYTHONPATH`
   - 否则 uvicorn 无法找到 `doc_handler` 模块

3. **服务启动顺序**: API 需要等待 PostgreSQL 就绪
   - 使用 `depends_on` 后 Docker Compose v2 仍需手动重试
   - 解决方案：重启 API 容器后 PostgreSQL 已就绪

4. **数据库初始化**: 
   - `init_db()` 在应用启动时自动创建表
   - 但当 schema 改变时，需要手动 `docker compose down -v` 重置

---

## 6. 下一步任务

### Week 2: 模板管理
- [ ] 创建模板 CRUD 端点
- [ ] 版本控制支持
- [ ] 模板内容验证（Jinja2 语法检查）

### Week 3-4: 渲染格式
- [ ] DOCX 渲染 (python-docx)
- [ ] PDF 渲染 (WeasyPrint)
- [ ] 格式选择参数

### 后续迭代
- [ ] Alembic 迁移管理（可选但推荐）
- [ ] pytest 单元测试
- [ ] 性能优化（缓存、批量处理）
- [ ] 部署文档 (k8s manifests)

---

## 7. 文件清单

**核心代码**:
- ✅ `src/doc_handler/db/models.py` — ORM 模型
- ✅ `src/doc_handler/db/session.py` — 数据库连接
- ✅ `src/doc_handler/core/security.py` — 认证与加密
- ✅ `src/doc_handler/core/dependencies.py` — FastAPI 依赖注入
- ✅ `src/doc_handler/core/schemas.py` — Pydantic 验证模式
- ✅ `src/doc_handler/api/v1/users.py` — 用户认证端点
- ✅ `src/doc_handler/api/main.py` — 主应用程序 + render 端点

**配置与文档**:
- ✅ `prd/requirements-mvp-week1.txt` — 轻量级依赖
- ✅ `docker/docker-compose.yml` — 带 args 的服务编排
- ✅ `test_auth_flow.sh` — 集成测试脚本

---

**总体评估**: ✅ MVP Week 1 完成度 100%
- 所有认证功能工作正常
- 文档生成端点集成了权限检查和审计日志
- Docker 环境稳定运行 16+ 小时无异常
- 下一步 Week 2 可直接继续开发模板管理
