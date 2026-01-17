# 🔧 Hao Content Handler Service - 后端服务启动指南

本文档说明如何使用启动脚本快速启动后端服务进行功能测试。

## 🚀 快速开始

### 1. 启动后端服务

```bash
# 启动所有服务（推荐）
./start_backend.sh start

# 或者直接启动（如果脚本没有执行权限）
bash start_backend.sh start
```

### 2. 验证服务状态

启动完成后，脚本会显示服务状态信息：

```
🔗 服务访问地址:
  📡 API 服务:     http://localhost:8000
  🌐 API 文档:     http://localhost:8000/docs
  🔄 替代文档:     http://localhost:8000/redoc
  📊 Flower监控:   http://localhost:5555
  🪣 MinIO控制台:  http://localhost:9001

🗄️ 数据库信息:
  PostgreSQL: localhost:5432/docdb
  用户名: postgres
  密码: postgres

⚡ 缓存服务:
  Redis: localhost:6379

💾 对象存储:
  MinIO: localhost:9000
  用户名: minioadmin
  密码: minioadmin
```

### 3. 测试API功能

#### 健康检查
```bash
curl http://localhost:8000/health
```

#### 单文档渲染测试
```bash
curl -X POST http://localhost:8000/v1/render \
  -H "Content-Type: application/json" \
  -d '{
    "template": "<h1>{{title}}</h1><p>{{content}}</p>",
    "data": {
      "title": "API测试文档",
      "content": "这是通过API生成的测试文档"
    },
    "format": "html"
  }'
```

#### 批处理渲染测试
```bash
curl -X POST http://localhost:8000/v1/render-batch \
  -H "Content-Type: application/json" \
  -d '{
    "tasks": [
      {
        "template_name": "test.html",
        "template_data": {
          "title": "批量测试文档",
          "content": "这是批量渲染的测试文档"
        },
        "output_format": "pdf"
      }
    ],
    "max_concurrent": 2
  }'
```

### 4. 前端功能测试

启动后端服务后，您可以访问前端演示页面进行完整的功能测试：

- **主页**: `http://localhost:8080/`
- **发票管理系统**: `http://localhost:8080/business_demo.html` ⭐
- **API测试工具**: `http://localhost:8080/api_test.html` ⭐
- **文档生成器**: `http://localhost:8080/document_generator.html`
- **功能演示**: `http://localhost:8080/demo_page.html`
- **系统测试**: `http://localhost:8080/test_demo.html`

## 📋 脚本功能详解

### 启动服务 (`start`)

完整的启动流程：
1. ✅ 检查Docker环境
2. ✅ 检查端口占用
3. ✅ 启动所有服务容器
4. ✅ 等待服务就绪
5. ✅ 显示访问地址
6. ✅ 提供使用说明

### 其他命令

#### 停止服务
```bash
./start_backend.sh stop
```

#### 重启服务
```bash
./start_backend.sh restart
```

#### 查看服务状态
```bash
./start_backend.sh status
```

#### 查看服务日志
```bash
./start_backend.sh logs
```

#### 清理数据卷（危险操作）
```bash
./start_backend.sh clean
```

#### 显示帮助信息
```bash
./start_backend.sh help
```

## 🏗️ 服务架构

启动脚本会启动以下完整的服务栈：

### 核心服务
- **API服务** (FastAPI) - 主应用服务，端口8000
- **PostgreSQL** - 主数据库，端口5432
- **Redis** - 缓存和任务队列，端口6379
- **MinIO** - 对象存储，端口9000/9001

### 辅助服务
- **Celery Worker** - 异步任务处理
- **Flower** - Celery监控界面，端口5555

### 网络拓扑
```
前端演示 (localhost:8080)
    ↓
API服务 (localhost:8000)
    ↙        ↘
Redis       PostgreSQL
(6379)      (5432)
    ↘        ↙
   Celery Worker
   ↙
 MinIO (9000)
```

## 🔧 故障排除

### 常见问题

#### 1. Docker未安装
```bash
# macOS
brew install --cask docker

# Ubuntu/Debian
sudo apt update
sudo apt install docker.io docker-compose

# Windows
# 下载并安装 Docker Desktop
```

#### 2. 端口被占用
```bash
# 检查端口占用
lsof -i :8000

# 杀死占用进程
kill -9 <PID>
```

#### 3. 服务启动失败
```bash
# 查看详细日志
./start_backend.sh logs

# 检查Docker状态
docker ps -a

# 重启服务
./start_backend.sh restart
```

#### 4. 数据库连接问题
```bash
# 进入数据库容器
docker exec -it hao_doc_db psql -U postgres -d docdb

# 检查表结构
\d
```

#### 5. API服务无法访问
```bash
# 检查服务状态
curl http://localhost:8000/health

# 查看API日志
docker logs hao_doc_api
```

### 服务健康检查

#### 手动检查各服务状态
```bash
# API服务
curl http://localhost:8000/health

# 数据库
docker exec hao_doc_db pg_isready -U postgres

# Redis
docker exec hao_doc_redis redis-cli ping

# MinIO
curl http://localhost:9000/minio/health/ready
```

## 📊 性能监控

### Flower监控界面
访问 `http://localhost:5555` 查看：
- 活跃任务数量
- 任务执行时间
- 工作进程状态
- 任务队列长度

### API文档
访问以下地址查看完整的API文档：
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## 🛑 停止和清理

### 正常停止
```bash
./start_backend.sh stop
```

### 强制清理（删除数据）
```bash
./start_backend.sh clean
```
⚠️ **警告**: 此操作会删除所有数据库数据和上传的文件！

## 🎯 测试建议

### 功能测试清单
- [ ] API健康检查通过
- [ ] 单文档渲染正常
- [ ] 批处理渲染正常
- [ ] 前端页面可以调用API
- [ ] 文件下载功能正常
- [ ] 错误处理正确

### 性能测试
- [ ] 并发请求处理
- [ ] 大文件处理
- [ ] 长时间运行任务
- [ ] 内存和CPU使用情况

## 📞 支持

如果遇到启动问题：

1. 检查 `./start_backend.sh logs` 的输出
2. 验证Docker环境配置
3. 确认端口未被其他服务占用
4. 查看项目Issues和文档

---

**最后更新**: 2026年1月16日
