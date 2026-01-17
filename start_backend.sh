#!/bin/bash

# Hao Content Handler Service - 后端服务启动脚本
# 用于快速启动完整的后端服务栈进行功能测试

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查命令是否存在
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# 检查Docker是否安装
check_docker() {
    log_info "检查Docker安装..."
    if ! command_exists docker; then
        log_error "Docker 未安装。请先安装 Docker: https://docs.docker.com/get-docker/"
        exit 1
    fi

    # 检查Docker Compose（支持新旧版本）
    DOCKER_COMPOSE_CMD=""
    if command_exists docker-compose; then
        DOCKER_COMPOSE_CMD="docker-compose"
        log_info "检测到 docker-compose 命令"
    elif docker compose version >/dev/null 2>&1; then
        DOCKER_COMPOSE_CMD="docker compose"
        log_info "检测到 'docker compose' 命令（新版本）"
    else
        log_error "Docker Compose 未安装或不可用。"
        log_error "请安装 Docker Compose:"
        log_error "  - Ubuntu/Debian: sudo apt install docker-compose-plugin"
        log_error "  - 或安装独立版本: https://docs.docker.com/compose/install/"
        exit 1
    fi

    log_success "Docker 和 Docker Compose 已安装"
}

# 检查端口是否被占用
check_ports() {
    log_info "检查端口占用情况..."

    local ports=(8000 5432 6379 9000 9001 5555)
    local occupied_ports=()

    for port in "${ports[@]}"; do
        if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
            occupied_ports+=($port)
        fi
    done

    if [ ${#occupied_ports[@]} -ne 0 ]; then
        log_warning "以下端口已被占用: ${occupied_ports[*]}"
        log_warning "请停止占用这些端口的进程，或修改docker-compose.yml中的端口映射"
        read -p "是否继续启动？(y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    else
        log_success "所有必需端口都可用"
    fi
}

# 启动服务
start_services() {
    log_info "启动 Hao Content Handler Service..."

    # 进入docker目录
    cd docker

    # 启动服务
    $DOCKER_COMPOSE_CMD up -d

    # 返回上级目录
    cd ..

    log_success "服务启动命令已执行"
}

# 等待服务就绪
wait_for_services() {
    log_info "等待服务启动完成..."

    # 等待PostgreSQL
    log_info "等待 PostgreSQL 启动..."
    timeout=60
    while [ $timeout -gt 0 ]; do
        if $DOCKER_COMPOSE_CMD -f docker/docker-compose.yml exec -T db pg_isready -U postgres >/dev/null 2>&1; then
            log_success "PostgreSQL 已就绪"
            break
        fi
        sleep 2
        timeout=$((timeout - 2))
    done

    if [ $timeout -le 0 ]; then
        log_warning "PostgreSQL 启动超时，但服务可能仍在启动中"
    fi

    # 等待Redis
    log_info "等待 Redis 启动..."
    timeout=30
    while [ $timeout -gt 0 ]; do
        if $DOCKER_COMPOSE_CMD -f docker/docker-compose.yml exec -T redis redis-cli ping >/dev/null 2>&1; then
            log_success "Redis 已就绪"
            break
        fi
        sleep 1
        timeout=$((timeout - 1))
    done

    if [ $timeout -le 0 ]; then
        log_warning "Redis 启动超时，但服务可能仍在启动中"
    fi

    # 等待API服务
    log_info "等待 API 服务启动..."
    timeout=120
    while [ $timeout -gt 0 ]; do
        if curl -f http://localhost:8000/v1/monitoring/health >/dev/null 2>&1; then
            log_success "API 服务已就绪"
            break
        fi
        sleep 2
        timeout=$((timeout - 2))
    done

    if [ $timeout -le 0 ]; then
        log_warning "API 服务启动超时，请检查服务日志"
    fi
}

# 显示服务状态
show_status() {
    log_info "服务状态信息:"
    echo ""
    echo "🔗 服务访问地址:"
    echo "  📡 API 服务:     http://localhost:8000"
    echo "  🌐 API 文档:     http://localhost:8000/docs"
    echo "  🔄 替代文档:     http://localhost:8000/redoc"
    echo "  📊 Flower监控:   http://localhost:5555"
    echo "  🪣 MinIO控制台:  http://localhost:9001"
    echo ""
    echo "🗄️ 数据库信息:"
    echo "  PostgreSQL: localhost:5432/docdb"
    echo "  用户名: postgres"
    echo "  密码: postgres"
    echo ""
    echo "⚡ 缓存服务:"
    echo "  Redis: localhost:6379"
    echo ""
    echo "💾 对象存储:"
    echo "  MinIO: localhost:9000"
    echo "  用户名: minioadmin"
    echo "  密码: minioadmin"
    echo ""
}

# 显示使用说明
show_usage() {
    echo ""
    echo "📖 使用说明:"
    echo "1. 前端演示页面: http://localhost:8080/"
    echo "2. API测试工具: http://localhost:8080/api_test.html"
    echo "3. 发票管理系统: http://localhost:8080/business_demo.html"
    echo "4. 文档生成器: http://localhost:8080/document_generator.html"
    echo ""
    echo "🧪 测试API接口:"
    echo "curl http://localhost:8000/v1/monitoring/health"
    echo "curl http://localhost:8000/v1/render -X POST -H \"Content-Type: application/json\" -d '{\"template\":\"<h1>{{title}}</h1>\",\"data\":{\"title\":\"测试\"},\"format\":\"html\"}'"
    echo ""
    echo "🔧 故障排除:"
    echo "• 如果服务启动失败，运行: ./start_backend.sh logs"
    echo "• 如果前端页面无法访问，检查前端服务是否运行: python3 -m http.server 8080"
    echo "• 如果API调用失败，检查服务状态: ./start_backend.sh status"
    echo "• 如果需要完全重置，运行: ./start_backend.sh clean"
    echo ""task
}

# 停止服务
stop_services() {
    log_info "停止服务..."
    cd docker
    $DOCKER_COMPOSE_CMD down
    cd ..
    log_success "服务已停止"
}

# 显示帮助信息
show_help() {
    echo "Hao Content Handler Service - 后端服务启动脚本"
    echo ""
    echo "用法:"
    echo "  $0 start          启动所有服务"
    echo "  $0 stop           停止所有服务"
    echo "  $0 restart        重启所有服务"
    echo "  $0 status         显示服务状态"
    echo "  $0 logs           显示服务日志"
    echo "  $0 clean          停止服务并清理数据卷"
    echo "  $0 help           显示此帮助信息"
    echo ""
    echo "快速开始:"
    echo "  ./start_backend.sh start"
    echo ""
}

# 主函数
main() {
    case "${1:-start}" in
        "start")
            echo "🚀 启动 Hao Content Handler Service"
            echo "======================================"
            check_docker
            check_ports
            start_services
            wait_for_services
            show_status
            show_usage
            log_success "后端服务启动完成！"
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            log_info "重启服务..."
            stop_services
            sleep 5  # 增加等待时间确保服务完全停止
            log_info "重新构建并启动服务..."
            cd docker
            $DOCKER_COMPOSE_CMD down  # 先停止
            sleep 2
            $DOCKER_COMPOSE_CMD up -d --build  # 重新构建并启动
            cd ..
            log_success "服务重启命令已执行"
            wait_for_services
            show_status
            show_usage
            log_success "服务重启完成！"
            ;;
        "status")
            log_info "检查服务状态..."
            if curl -f http://localhost:8000/health >/dev/null 2>&1; then
                log_success "API 服务正在运行"
            else
                log_error "API 服务未运行"
            fi

            $DOCKER_COMPOSE_CMD -f docker/docker-compose.yml ps
            ;;
        "logs")
            log_info "显示服务日志..."
            cd docker
            $DOCKER_COMPOSE_CMD logs -f --tail=50
            ;;
        "clean")
            log_warning "这将停止服务并删除所有数据卷！"
            read -p "确定要继续吗？(y/N): " -n 1 -r
            echo
            if [[ $REPLY =~ ^[Yy]$ ]]; then
                cd docker
                $DOCKER_COMPOSE_CMD down -v
                cd ..
                log_success "服务已停止，数据卷已清理"
            fi
            ;;
        "help"|*)
            show_help
            ;;
    esac
}

# 如果脚本被直接执行
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi