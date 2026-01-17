# GitHub CI/CD 部署指南

本文档说明如何设置和使用 GitHub Actions 进行 CI/CD 部署。

## 📋 前置要求

1. **GitHub 仓库设置**
   - 确保代码已推送到 GitHub 仓库
   - 主分支为 `main`，开发分支为 `develop`

2. **GitHub Container Registry**
   - 确保仓库启用了 GitHub Container Registry
   - 在仓库设置中启用 "Packages"

3. **GitHub Pages** (可选，用于演示页面部署)
   - 在仓库设置中启用 GitHub Pages
   - 选择 "GitHub Actions" 作为源

## 🚀 CI/CD 工作流

### 主要工作流：`.github/workflows/ci-cd.yml`

#### 功能特性
- **自动化测试** - 代码检查、类型检查、单元测试
- **代码质量** - flake8 代码规范检查，mypy 类型检查
- **测试覆盖率** - 生成覆盖率报告并上传到 Codecov
- **Docker 构建** - 自动构建并推送 Docker 镜像到 GHCR
- **环境部署** - 支持 staging 和 production 环境

#### 触发条件
- `main` 分支推送或 PR
- `develop` 分支推送

#### 工作流阶段

1. **测试阶段** (`test`)
   - 设置 Python 3.11 环境
   - 安装依赖包
   - 运行代码规范检查
   - 执行类型检查
   - 运行完整测试套件
   - 生成测试覆盖率报告

2. **构建阶段** (`build-and-push`)
   - 登录到 GitHub Container Registry
   - 构建 Docker 镜像
   - 推送镜像到 GHCR

3. **部署阶段**
   - **Staging**: `develop` 分支自动部署到测试环境
   - **Production**: `main` 分支自动部署到生产环境

### 演示页面部署：`.github/workflows/deploy-demo.yml`

#### 功能特性
- 自动部署演示页面到 GitHub Pages
- 静态文件托管，无需服务器

#### 触发条件
- `main` 分支推送（当演示文件变更时）
- 手动触发 (`workflow_dispatch`)

## 🔧 配置步骤

### 1. 启用必要的 GitHub 功能

#### GitHub Container Registry
```bash
# 在仓库设置中：
# Settings → Packages → (确保启用了 packages)
```

#### GitHub Pages
```bash
# 在仓库设置中：
# Settings → Pages → Source: "GitHub Actions"
```

### 2. 设置环境变量和密钥

#### 必需的密钥 (Settings → Secrets and variables → Actions)

```bash
# 如果需要连接外部服务，可以添加：
# DATABASE_URL - 数据库连接字符串
# REDIS_URL - Redis 连接字符串
# API_SECRET_KEY - API 密钥
# DOCKER_USERNAME - Docker Hub 用户名 (如果不使用 GHCR)
# DOCKER_PASSWORD - Docker Hub 密码
```

#### 环境配置 (Settings → Environments)

创建两个环境：
- **staging** - 测试环境
- **production** - 生产环境

### 3. 自定义部署配置

#### 修改部署命令

在 `ci-cd.yml` 中的部署步骤，根据你的基础设施修改：

```yaml
# 对于 Kubernetes 部署
- name: Deploy to production
  run: |
    kubectl apply -f k8s/production/
    kubectl rollout status deployment/hao-content-handler

# 对于 Docker Compose 部署
- name: Deploy to production
  run: |
    ssh user@production-server << 'EOF'
      cd /path/to/app
      docker-compose pull
      docker-compose up -d
      docker-compose logs -f --tail=50
    EOF
```

#### 修改服务依赖

如果你的应用不需要 PostgreSQL 或 Redis，可以在 `ci-cd.yml` 中移除相应的服务。

## 📊 监控和日志

### 查看工作流运行状态

1. 进入仓库的 **Actions** 标签页
2. 点击最新的 workflow 运行
3. 查看每个步骤的日志和状态

### 测试覆盖率

- 访问 [Codecov](https://codecov.io/) 查看详细覆盖率报告
- 覆盖率报告会自动上传到 Codecov

### 容器镜像

- 访问仓库的 **Packages** 标签页查看构建的 Docker 镜像
- 镜像标签格式：`latest`, `{branch-name}`, `{branch-name}-{commit-sha}`

## 🚀 演示页面部署

演示页面会自动部署到 GitHub Pages，你可以通过以下地址访问：

```
https://[用户名].github.io/[仓库名]/
```

例如：
```
https://yourusername.github.io/hao-content-handler-service/
```

## 🛠️ 故障排除

### 常见问题

#### 1. Docker 构建失败
```bash
# 检查 Dockerfile 是否正确
docker build -f docker/Dockerfile.api .

# 检查是否有语法错误
docker build --no-cache -f docker/Dockerfile.api .
```

#### 2. 测试失败
```bash
# 本地运行测试
pip install -r requirements.txt
pytest tests/ -v

# 检查数据库连接
# 确保 PostgreSQL 和 Redis 服务正在运行
```

#### 3. 部署失败
```bash
# 检查环境变量是否正确设置
# 确认目标服务器可以访问
# 检查 SSH 密钥或 API 令牌
```

### 调试步骤

1. **查看工作流日志**
   - 在 Actions 标签页查看详细日志
   - 检查错误信息和堆栈跟踪

2. **本地测试**
   ```bash
   # 测试 Docker 构建
   docker build -f docker/Dockerfile.api -t test-image .

   # 测试应用启动
   docker run -p 8000:8000 test-image
   ```

3. **手动触发工作流**
   - 在 Actions 标签页手动运行 workflow
   - 用于测试配置更改

## 📝 最佳实践

### 分支策略
- `main`: 生产就绪代码
- `develop`: 开发分支，包含最新功能
- `feature/*`: 功能分支

### 提交规范
```bash
# 好的提交信息示例
feat: add batch rendering API
fix: resolve PDF rendering timeout
docs: update API documentation
test: add performance benchmarks
```

### 环境变量管理
- 使用 GitHub Secrets 存储敏感信息
- 为不同环境使用不同的配置
- 使用环境变量覆盖默认配置

### 监控和告警
- 设置分支保护规则
- 监控测试失败和构建失败
- 配置 Slack 或邮件通知

## 📞 支持

如果遇到部署问题：

1. 检查 GitHub Actions 文档
2. 查看仓库的 Issues
3. 联系开发团队

---

**最后更新**: 2026年1月16日
