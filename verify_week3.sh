#!/bin/bash

# Week 3 最终部署验证脚本

set -e

echo "╔════════════════════════════════════════════════════════╗"
echo "║       Week 3 部署验证脚本                               ║"
echo "║       多格式文档渲染系统 - 完整检查                      ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 检查计数
TOTAL=0
PASSED=0

# 辅助函数
check() {
    TOTAL=$((TOTAL + 1))
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $1"
        PASSED=$((PASSED + 1))
    else
        echo -e "${RED}✗${NC} $1"
    fi
}

section() {
    echo ""
    echo -e "${BLUE}═══ $1 ═══${NC}"
}

# 1. Docker 检查
section "Docker 环境检查"

docker --version > /dev/null 2>&1
check "Docker 已安装"

docker-compose --version > /dev/null 2>&1
check "Docker Compose 已安装"

docker ps -q >/dev/null 2>&1
check "Docker 守护进程运行"

# 2. 容器检查
section "容器状态检查"

docker ps | grep hao_doc_api > /dev/null 2>&1
check "API 容器运行中"

docker ps | grep hao_doc_db > /dev/null 2>&1
check "数据库容器运行中"

docker ps | grep hao_doc_redis > /dev/null 2>&1
check "Redis 容器运行中"

# 3. API 连接检查
section "API 连接检查"

curl -s http://localhost:8000/docs > /dev/null 2>&1
check "API 文档端点可访问"

curl -s http://localhost:8000/openapi.json > /dev/null 2>&1
check "OpenAPI 端点可访问"

# 4. 认证流测试
section "认证流测试"

REGISTER=$(curl -s -X POST http://localhost:8000/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "verify_'$(date +%s)'@test.com", "password": "testpass123"}')

echo "$REGISTER" | grep -q "id" 
check "用户注册成功"

EMAIL=$(echo "$REGISTER" | python3 -c "import sys, json; print(json.load(sys.stdin)['email'])" 2>/dev/null)

LOGIN=$(curl -s -X POST http://localhost:8000/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "'$EMAIL'", "password": "testpass123"}')

echo "$LOGIN" | grep -q "access_token"
check "用户登录成功"

TOKEN=$(echo "$LOGIN" | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])" 2>/dev/null)

# 5. HTML 渲染测试
section "HTML 渲染测试"

HTML_RESPONSE=$(curl -s -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "<p>Test {{var}}</p>", "data": {"var": "HTML"}, "format": "html"}')

echo "$HTML_RESPONSE" | grep -q "success"
check "HTML 渲染成功"

echo "$HTML_RESPONSE" | grep -q ".html"
check "HTML 文件生成"

# 6. DOCX 渲染测试
section "DOCX 渲染测试"

DOCX_RESPONSE=$(curl -s -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "# Test\n{{content}}", "data": {"content": "DOCX"}, "format": "docx"}')

echo "$DOCX_RESPONSE" | grep -q "success"
check "DOCX 渲染成功"

echo "$DOCX_RESPONSE" | grep -q ".docx"
check "DOCX 文件生成"

# 7. PDF 渲染测试
section "PDF 渲染测试"

PDF_RESPONSE=$(curl -s -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "<h1>Test</h1>", "data": {}, "format": "pdf"}')

echo "$PDF_RESPONSE" | grep -q "success"
check "PDF 渲染成功"

echo "$PDF_RESPONSE" | grep -q ".pdf"
check "PDF 文件生成"

# 8. 错误处理测试
section "错误处理测试"

ERROR_RESPONSE=$(curl -s -X POST http://localhost:8000/v1/render \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"template": "test", "data": {}, "format": "pptx"}')

echo "$ERROR_RESPONSE" | grep -q "Unsupported format"
check "不支持格式错误处理"

# 9. 测试套件检查
section "单元测试检查"

docker exec hao_doc_api python3 -m pytest tests/test_auth.py -q > /dev/null 2>&1
check "认证测试通过"

docker exec hao_doc_api python3 -m pytest tests/test_rendering.py -q > /dev/null 2>&1
check "渲染测试通过"

docker exec hao_doc_api python3 -m pytest tests/ -q > /dev/null 2>&1
check "所有测试通过"

# 10. 文档检查
section "文档文件检查"

test -f "dev_records/week3_development_summary.md"
check "开发总结文档存在"

test -f "dev_records/WEEK3_QUICK_REFERENCE.md"
check "快速参考文档存在"

test -f "dev_records/WEEK3_VERIFICATION_REPORT.md"
check "验证报告文档存在"

# 11. 代码文件检查
section "代码文件检查"

test -f "src/doc_handler/renderers/__init__.py"
check "渲染器模块导出"

test -f "src/doc_handler/renderers/base.py"
check "基类文件存在"

test -f "src/doc_handler/renderers/html_renderer.py"
check "HTML 渲染器存在"

test -f "src/doc_handler/renderers/docx_renderer.py"
check "DOCX 渲染器存在"

test -f "src/doc_handler/renderers/pdf_renderer.py"
check "PDF 渲染器存在"

test -f "src/doc_handler/renderers/factory.py"
check "工厂模式文件存在"

# 12. 系统库检查
section "系统库检查"

docker exec hao_doc_api python3 -c "import jinja2" > /dev/null 2>&1
check "Jinja2 库可用"

docker exec hao_doc_api python3 -c "import docx" > /dev/null 2>&1
check "python-docx 库可用"

docker exec hao_doc_api python3 -c "import weasyprint" > /dev/null 2>&1
check "WeasyPrint 库可用"

# 最终统计
echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║                   验证结果总结                          ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
echo "总检查项: $TOTAL"
echo "通过项: $PASSED"
echo ""

if [ $PASSED -eq $TOTAL ]; then
    echo -e "${GREEN}✓ 所有检查通过!${NC}"
    echo ""
    echo "系统就绪用于生产部署 🚀"
    echo ""
    echo "下一步:"
    echo "  1. 阅读 dev_records/week3_development_summary.md"
    echo "  2. 检查 dev_records/WEEK3_VERIFICATION_REPORT.md"
    echo "  3. 使用 dev_records/WEEK3_QUICK_REFERENCE.md 操作 API"
    exit 0
else
    FAILED=$((TOTAL - PASSED))
    echo -e "${RED}✗ 有 $FAILED 个检查失败${NC}"
    echo ""
    echo "请排查上述失败项。"
    exit 1
fi
