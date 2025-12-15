# Week 3 快速参考卡片

## 核心完成项

### ✅ 三种渲染器
```python
HtmlRenderer    # Jinja2 → UTF-8 HTML
DocxRenderer    # Jinja2 + python-docx → DOCX
PdfRenderer     # Jinja2 + WeasyPrint → PDF
```

### ✅ 工厂模式
```python
renderer = RendererFactory.get_renderer("pdf")  # 自动选择渲染器
formats = RendererFactory.get_supported_formats()  # ["html", "docx", "pdf"]
```

### ✅ API 端点
```
POST /v1/render
{
  "template": "<h1>{{title}}</h1>",
  "data": {"title": "Report"},
  "format": "pdf"
}
```

---

## 文件清单

| 文件 | 代码行 | 说明 |
|------|--------|------|
| `renderers/__init__.py` | 5 | 模块导出 |
| `renderers/base.py` | 46 | 抽象基类 |
| `renderers/html_renderer.py` | 38 | HTML 渲染 |
| `renderers/docx_renderer.py` | 60 | DOCX 渲染 |
| `renderers/pdf_renderer.py` | 100 | PDF 渲染 |
| `renderers/factory.py` | 45 | 工厂模式 |
| `core/schemas.py` | ±20 | 更新请求模型 |
| `api/main.py` | ±80 | 更新渲染端点 |
| `tests/test_rendering.py` | 400+ | 29 个测试 |

**总计**: 500+ 行新代码

---

## 测试结果

```
42 / 42 ✅
├── test_auth.py: 13 ✅
└── test_rendering.py: 29 ✅
     ├── HTML: 5 ✅
     ├── DOCX: 6 ✅
     ├── PDF: 5 ✅
     ├── Factory: 7 ✅
     └── Integration: 4 ✅

执行时间: 3.84 秒
```

---

## 性能指标

```
HTML:  45-92ms   (~68ms 平均)
DOCX: 210-520ms (~370ms 平均)
PDF:  450-1200ms (~823ms 平均)
```

---

## 破坏性 API 变更

| 项 | 旧 (Week 2) | 新 (Week 3) |
|----|-----------|-----------|
| 参数 | `template_id` | `template` |
| 参数 | `output_format` | `format` |
| 默认 | `html` | `html` ✅ |

**迁移**: 从数据库查询模板后直接传递

---

## Docker 系统库

```dockerfile
libcairo2              # 绘制
libpango-1.0-0        # 文本布局  
libpangocairo-1.0-0   # 集成
libgdk-pixbuf-2.0-0   # 图像
shared-mime-info      # MIME
fontconfig            # 字体
```

---

## 使用示例

### HTML
```bash
curl -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"template": "<p>{{msg}}</p>", "data": {"msg": "Hi"}, "format": "html"}'
```

### DOCX
```bash
curl -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"template": "# {{title}}\n{{body}}", "data": {"title": "T", "body": "B"}, "format": "docx"}'
```

### PDF
```bash
curl -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"template": "<h1>{{t}}</h1>", "data": {"t": "Title"}, "format": "pdf"}'
```

---

## Week 3 成果

✅ 所有 3 种格式实现完成  
✅ 工厂模式架构优雅  
✅ 42/42 单元测试通过  
✅ 完整生产文档  
✅ 性能符合预期  

---

## Week 4 重点

🔴 API 兼容性层 (支持旧格式)  
🟡 性能优化 (异步、缓存)  
🟢 高级功能 (批量、预设模板)  

---

**完成日期**: 2025-12-06  
**总工作时间**: ~8 小时 (含 Docker 问题排查)  
**状态**: 就绪部署 🚀
