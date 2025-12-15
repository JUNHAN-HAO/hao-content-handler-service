# Week 3-4 开发规划 - 多格式文档渲染

**规划日期**: 2025年12月6日  
**预期完成**: 2025年12月20日  
**优先级**: 🔴 高 (核心功能)

## 📋 概述

Week 3-4 将实现文档多格式渲染功能，将当前的 Jinja2 HTML 渲染扩展到 DOCX 和 PDF 格式。这是文档处理系统的核心功能。

## 🎯 目标

### 主目标
- ✅ 支持 DOCX 格式渲染
- ✅ 支持 PDF 格式渲染  
- ✅ 保存模板内容到数据库
- ✅ 动态格式选择
- ✅ 批量文档生成

### 衡量标准
- 单个渲染 < 5 秒 (1000 页文档)
- 支持 3+ 模板格式
- 错误恢复能力
- 审计日志完整

## 📊 任务分解

### Week 3 主要任务 (基础实现)

#### Task 3.1: 依赖和环境配置
**工作量**: 2 小时

```bash
# 需要新增包
python-docx==0.8.11        # DOCX 生成
WeasyPrint==52.1           # PDF 渲染
pdfkit==1.0.0              # PDF 工具包 (备选)
pillow==9.5.0              # 图片处理
reportlab==4.0.4           # PDF 底层库

# 更新 requirements
prd/requirements-mvp-week3.txt  # 新文件
```

**DockerFile 更新**:
```dockerfile
# 需要系统依赖
RUN apt-get update && apt-get install -y \
    libpango-1.0-0 libpango1.0-dev \
    libpangoft2-1.0-0 libpangoft2-1.0-dev \
    libcairo2 libcairo2-dev \
    libgdk-pixbuf2.0-0 libgdk-pixbuf2.0-dev \
    && rm -rf /var/lib/apt/lists/*
```

**验收**:
- [ ] requirements 文件完整
- [ ] Docker 构建成功
- [ ] 导入无错误

---

#### Task 3.2: 渲染引擎架构
**工作量**: 4 小时

新增 `src/doc_handler/renderers/` 模块:

```
src/doc_handler/renderers/
├── __init__.py
├── base.py              # 抽象基类
├── html_renderer.py     # Jinja2 HTML (现有)
├── docx_renderer.py     # DOCX 生成
├── pdf_renderer.py      # PDF 生成
└── factory.py           # 工厂模式
```

**base.py** - 抽象接口:
```python
from abc import ABC, abstractmethod

class BaseRenderer(ABC):
    """文档渲染器基类"""
    
    @abstractmethod
    def render(self, template: str, data: dict) -> bytes:
        """将模板渲染为特定格式的字节"""
        pass
    
    @abstractmethod
    def get_content_type(self) -> str:
        """返回 MIME 类型"""
        pass
```

**factory.py** - 渲染器工厂:
```python
class RendererFactory:
    """工厂模式获取适当的渲染器"""
    
    _renderers = {
        "html": HtmlRenderer,
        "docx": DocxRenderer,
        "pdf": PdfRenderer
    }
    
    @classmethod
    def get_renderer(cls, format: str) -> BaseRenderer:
        renderer_class = cls._renderers.get(format.lower())
        if not renderer_class:
            raise ValueError(f"Unsupported format: {format}")
        return renderer_class()
```

**验收**:
- [ ] 4 个文件创建完成
- [ ] 工厂模式实现
- [ ] 接口文档完整

---

#### Task 3.3: HTML 渲染器重构
**工作量**: 1 小时

迁移现有 Jinja2 逻辑:

```python
# src/doc_handler/renderers/html_renderer.py

class HtmlRenderer(BaseRenderer):
    """HTML/Jinja2 渲染器"""
    
    def render(self, template: str, data: dict) -> bytes:
        try:
            jinja_template = Template(template)
            html = jinja_template.render(**data)
            return html.encode('utf-8')
        except Exception as e:
            raise TemplateRenderError(f"Template error: {str(e)}")
    
    def get_content_type(self) -> str:
        return "text/html"
```

**迁移步骤**:
```python
# 旧代码 (main.py 中)
jinja_template = Template(template_string)

# 新代码
renderer = RendererFactory.get_renderer("html")
html_bytes = renderer.render(template_string, data_dict)
```

**验收**:
- [ ] 现有测试通过
- [ ] 集成测试通过
- [ ] 无性能衰退

---

#### Task 3.4: DOCX 渲染器实现
**工作量**: 6 小时

```python
# src/doc_handler/renderers/docx_renderer.py

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from jinja2 import Template
import io

class DocxRenderer(BaseRenderer):
    """Word 文档 (.docx) 渲染器"""
    
    def render(self, template: str, data: dict) -> bytes:
        """
        将模板字符串渲染为 DOCX 格式
        
        支持的模板:
        - {{variable}}  → 文本替换
        - {{#section}} → 条件渲染
        - {{@list}}    → 列表渲染
        """
        # 步骤 1: 创建 Jinja2 模板
        jinja_template = Template(template)
        rendered_html = jinja_template.render(**data)
        
        # 步骤 2: 创建 DOCX 文档
        doc = Document()
        
        # 步骤 3: 解析并插入内容
        # 简单版本: 直接插入段落
        for paragraph_text in rendered_html.split('\n'):
            if paragraph_text.strip():
                doc.add_paragraph(paragraph_text)
        
        # 步骤 4: 转换为字节
        output = io.BytesIO()
        doc.save(output)
        output.seek(0)
        return output.read()
    
    def get_content_type(self) -> str:
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
```

**进阶功能** (Week 4):
- [ ] 富文本支持 (粗体、斜体、颜色)
- [ ] 表格渲染
- [ ] 图片插入
- [ ] 页眉/页脚
- [ ] 样式模板

**验收**:
- [ ] 基础文本渲染工作
- [ ] MIME 类型正确
- [ ] 输出可在 MS Word 打开

---

#### Task 3.5: PDF 渲染器实现
**工作量**: 5 小时

```python
# src/doc_handler/renderers/pdf_renderer.py

from jinja2 import Template
from weasyprint import HTML, CSS
import io

class PdfRenderer(BaseRenderer):
    """PDF 文档渲染器"""
    
    def render(self, template: str, data: dict) -> bytes:
        """
        使用 HTML → PDF 流程渲染 PDF
        支持 HTML 和 CSS 样式
        """
        # 步骤 1: 渲染 Jinja2 HTML
        jinja_template = Template(template)
        html_content = jinja_template.render(**data)
        
        # 步骤 2: 使用 WeasyPrint 转换
        # 包装为完整的 HTML 文档
        full_html = f"""
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                h1 {{ color: #333; }}
            </style>
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        # 步骤 3: 转换
        html = HTML(string=full_html)
        pdf_bytes = html.write_pdf()
        return pdf_bytes
    
    def get_content_type(self) -> str:
        return "application/pdf"
```

**配置优化**:
```python
# 高级配置
CSS_RESOURCES = {
    "font-size": "11pt",
    "font-family": "Arial, sans-serif",
    "page-size": "A4",
    "margin": "2cm"
}

# 用于大文档优化
WEASYPRINT_OPTIONS = {
    "enable_hinting": False,  # 加快速度
    "uncompressed_pdf": False  # 压缩 PDF
}
```

**验收**:
- [ ] PDF 生成无错误
- [ ] 文件可用 PDF 读取器打开
- [ ] 中文字体正常显示
- [ ] 性能 < 5 秒 (1000 页)

---

#### Task 3.6: 端点集成
**工作量**: 3 小时

更新 `/v1/render` 端点支持格式参数:

**修改 RenderRequest 模式**:
```python
# src/doc_handler/core/schemas.py

class DocumentRenderRequest(BaseModel):
    """文档渲染请求"""
    template: str                    # 模板字符串
    data: dict = Field(default_factory=dict)  # 模板数据
    format: str = "html"            # 渲染格式: html/docx/pdf
    
    class Config:
        schema_extra = {
            "example": {
                "template": "<p>Invoice #{{id}}</p>",
                "data": {"id": "INV-001"},
                "format": "pdf"
            }
        }
```

**修改 main.py render 端点**:
```python
@app.post("/v1/render")
async def render_document(
    request: DocumentRenderRequest,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """渲染文档"""
    try:
        # 获取渲染器
        renderer = RendererFactory.get_renderer(request.format)
        
        # 渲染
        document_bytes = renderer.render(request.template, request.data)
        
        # 生成文件名
        extension = "html" if request.format == "html" else request.format
        filename = f"{generate_id()}.{extension}"
        
        # 保存文件
        output_path = os.path.join(GENERATED_DIR, filename)
        with open(output_path, "wb") as f:
            f.write(document_bytes)
        
        # 数据库记录
        document = Document(
            filename=filename,
            output_format=request.format,
            storage_path=output_path,
            file_size=len(document_bytes),
            generated_by=current_user.user_id,
            document_metadata={"format": request.format}
        )
        db.add(document)
        db.commit()
        
        # 审计日志
        audit_log = AuditLog(
            user_id=current_user.user_id,
            action="render",
            resource_type="document",
            resource_id=document.id,
            details={"format": request.format, "size": len(document_bytes)}
        )
        db.add(audit_log)
        db.commit()
        
        return {
            "status": "success",
            "document_id": document.id,
            "filename": filename,
            "format": request.format,
            "download_url": f"/v1/download/{filename}",
            "file_size": len(document_bytes)
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
```

**测试用例**:
```python
def test_render_docx(client):
    """测试 DOCX 渲染"""
    response = client.post(
        "/v1/render",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "template": "Invoice #{{id}}",
            "data": {"id": "001"},
            "format": "docx"
        }
    )
    assert response.status_code == 200
    assert response.json()["format"] == "docx"

def test_render_pdf(client):
    """测试 PDF 渲染"""
    response = client.post(
        "/v1/render",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "template": "Hello {{name}}!",
            "data": {"name": "World"},
            "format": "pdf"
        }
    )
    assert response.status_code == 200
    assert response.json()["format"] == "pdf"
```

**验收**:
- [ ] 3 种格式都能渲染
- [ ] 文件大小记录
- [ ] 审计日志记录
- [ ] 集成测试通过

---

### Week 4 主要任务 (优化和扩展)

#### Task 4.1: 模板内容存储
**工作量**: 3 小时

使用 Template.content 字段存储模板:

```python
# 创建模板时保存内容
template = Template(
    name="Invoice",
    description="...",
    content=template_string.encode('utf-8'),  # ← 新增
    format="docx",
    created_by=user_id
)

# render 端点支持 template_id
@app.post("/v1/render")
async def render_document(
    request: DocumentRenderRequest,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 如果指定了 template_id，从数据库加载
    if hasattr(request, 'template_id') and request.template_id:
        template_obj = db.query(Template).filter(
            Template.id == request.template_id,
            Template.created_by == current_user.user_id
        ).first()
        if not template_obj:
            raise HTTPException(status_code=404)
        request.template = template_obj.content.decode('utf-8')
    
    # 继续渲染...
```

**验收**:
- [ ] 模板保存到数据库
- [ ] render 支持 template_id
- [ ] 现有功能不破坏

---

#### Task 4.2: 批量文档生成
**工作量**: 4 小时

新增批量渲染端点:

```python
@app.post("/v1/render/batch")
async def render_batch(
    request: BatchRenderRequest,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """批量渲染文档"""
    # request.items = [
    #     {"template": "...", "data": {...}, "format": "pdf"},
    #     ...
    # ]
    
    results = []
    for item in request.items:
        try:
            renderer = RendererFactory.get_renderer(item.format)
            document_bytes = renderer.render(item.template, item.data)
            # ... 保存和记录
            results.append({"status": "success", "id": doc_id})
        except Exception as e:
            results.append({"status": "error", "error": str(e)})
    
    return {"results": results}
```

**验收**:
- [ ] 端点实现
- [ ] 错误处理
- [ ] 批量性能 (100+ 文件 < 60 秒)

---

#### Task 4.3: 异步渲染 (可选)
**工作量**: 6 小时

使用 Celery + Redis 异步渲染:

```python
# src/doc_handler/tasks.py
from celery import shared_task

@shared_task
def render_document_async(template, data, format):
    """后台渲染任务"""
    renderer = RendererFactory.get_renderer(format)
    return renderer.render(template, data)

# 使用
task = render_document_async.delay(template, data, "pdf")
task_id = task.id  # 轮询查询状态

# 查询状态
@app.get("/v1/render/status/{task_id}")
def get_render_status(task_id: str):
    task = render_document_async.AsyncResult(task_id)
    return {"status": task.status, "result": task.result}
```

**验收**:
- [ ] Celery 配置完成
- [ ] 异步端点工作
- [ ] 状态查询可用

---

#### Task 4.4: 性能优化
**工作量**: 4 小时

| 优化项 | 当前 | 目标 | 方法 |
|-------|------|------|------|
| 单文档 | 200ms | 100ms | 缓存渲染器 |
| 1000 页 | 5s+ | <5s | 流式生成 |
| PDF | 高 CPU | 低 CPU | Worker 池 |
| 内存 | 500MB | 200MB | 分块处理 |

**优化实现**:
```python
# 缓存渲染器
class RendererCache:
    _renderers = {}
    
    @classmethod
    def get_renderer(cls, format: str):
        if format not in cls._renderers:
            cls._renderers[format] = RendererFactory.get_renderer(format)
        return cls._renderers[format]

# 流式 PDF 生成
def render_large_pdf(template, data_list):
    for data_chunk in chunks(data_list, 10):
        yield render_pdf_chunk(template, data_chunk)
```

---

#### Task 4.5: 测试覆盖扩展
**工作量**: 3 小时

新增测试:

```python
# tests/test_rendering.py

class TestHtmlRendering:
    def test_html_success(self, client): ...
    def test_html_error_handling(self, client): ...

class TestDocxRendering:
    def test_docx_success(self, client): ...
    def test_docx_table_rendering(self, client): ...

class TestPdfRendering:
    def test_pdf_success(self, client): ...
    def test_pdf_large_document(self, client): ...

class TestBatchRendering:
    def test_batch_success(self, client): ...
    def test_batch_partial_failure(self, client): ...
```

**验收**:
- [ ] 30+ 新测试
- [ ] 覆盖率 > 95%

---

## 📅 时间表

### Week 3 (Dec 6-13, 2025)

| 日期 | 任务 | 工时 | 状态 |
|------|------|------|------|
| Dec 6-7 | 3.1-3.3 | 7h | 待做 |
| Dec 8-10 | 3.4-3.5 | 11h | 待做 |
| Dec 11-12 | 3.6 + 测试 | 8h | 待做 |
| Dec 13 | 集成和 bugfix | 6h | 待做 |
| **小计** | | **32h** | |

### Week 4 (Dec 13-20, 2025)

| 日期 | 任务 | 工时 | 状态 |
|------|------|------|------|
| Dec 13-15 | 4.1-4.2 | 7h | 待做 |
| Dec 16-18 | 4.3-4.4 | 10h | 待做 |
| Dec 19-20 | 4.5 + 文档 | 8h | 待做 |
| **小计** | | **25h** | |

**总计**: 57 工时 = ~2 周 (3 人一天 / 1.5 人全职)

---

## 🔗 依赖关系

```
3.1 依赖和环境配置
  ↓
3.2 渲染引擎架构
  ↓
3.3 HTML 重构 ←→ 3.4 DOCX ←→ 3.5 PDF
  ↓              ↓              ↓
  └─────────────→ 3.6 端点集成 ←─┘
                  ↓
                  测试验证
                  ↓
              Week 4 优化
```

---

## 📦 交付清单

### Week 3 可交付件
- [ ] `src/doc_handler/renderers/` 模块完整
- [ ] 3 种格式渲染工作
- [ ] `/v1/render` 支持 format 参数
- [ ] 单元测试 (100% 通过)
- [ ] 集成测试 (100% 通过)
- [ ] API 文档更新
- [ ] `dev_records/week3_development_summary.md`

### Week 4 可交付件
- [ ] 模板内容存储
- [ ] 批量渲染端点
- [ ] 异步渲染 (可选)
- [ ] 性能优化完成
- [ ] 完整测试覆盖
- [ ] 生产部署指南
- [ ] `dev_records/week4_development_summary.md`

---

## 🚨 风险和缓解

| 风险 | 影响 | 概率 | 缓解 |
|------|------|------|------|
| WeasyPrint CPU 高 | 性能 | 中 | 使用 Celery + Worker 池 |
| DOCX 兼容性 | 功能 | 低 | MS Office 测试 + 备选库 |
| PDF 中文支持 | 功能 | 中 | 字体嵌入 + 系统字体 |
| 大文件内存溢出 | 稳定性 | 中 | 流式处理 + 分块 |

---

## 📚 参考资源

- [python-docx 文档](https://python-docx.readthedocs.io/)
- [WeasyPrint 文档](https://weasyprint.org/)
- [Jinja2 模板指南](https://jinja.palletsprojects.com/)

---

## ✅ 准备就绪

**前提条件检查**:
- ✅ Week 1-2 完成 (认证 + 模板)
- ✅ 测试基础设施就位
- ✅ Docker 环境稳定
- ✅ API 文档工具 (Swagger) 可用

**建议的启动步骤**:
1. 日期: 2025-12-06
2. 命令: `git branch feature/rendering-formats`
3. 第一个 PR: 3.1 依赖配置

---

**规划者**: AI Assistant  
**最后更新**: 2025-12-06  
**下次审查**: 2025-12-13
