#!/bin/bash
# Hallucination Guard 启动脚本
# 启动防幻觉守护进程

set -e

# 获取脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# 颜色定义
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

# 检查 Python
log_info "检查 Python 环境..."
if ! command -v python3 &> /dev/null; then
    log_error "Python3 未安装"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
log_info "Python 版本: $PYTHON_VERSION"

# 检查依赖
log_info "检查依赖..."
if [ -f "$PROJECT_DIR/requirements.txt" ]; then
    pip3 install -q -r "$PROJECT_DIR/requirements.txt" 2>/dev/null || {
        log_warning "依赖安装可能需要权限，尝试使用 --user"
        pip3 install -q --user -r "$PROJECT_DIR/requirements.txt"
    }
    log_success "依赖检查完成"
else
    log_warning "未找到 requirements.txt"
fi

# 创建必要的目录
log_info "创建必要的目录..."
mkdir -p "$PROJECT_DIR/data/logs"
mkdir -p "$PROJECT_DIR/data/feedback"
log_success "目录创建完成"

# 检查配置文件
if [ ! -f "$PROJECT_DIR/config/guard_config.yaml" ]; then
    log_warning "配置文件不存在，使用默认配置"
fi

# 启动监控
echo ""
echo "========================================"
echo "   🛡️ Hallucination Guard 启动中..."
echo "========================================"
echo ""

log_info "项目目录: $PROJECT_DIR"
log_info "配置文件: config/guard_config.yaml"
log_info "日志目录: data/logs/"

echo ""
echo "启动选项:"
echo "  1. 单次扫描模式"
echo "  2. 交互式监控模式"
echo "  3. 运行测试"
echo "  4. 查看状态"
echo "  5. 退出"
echo ""

read -p "请选择模式 [1-5]: " choice

case $choice in
    1)
        echo ""
        read -p "请输入要扫描的文本: " text
        if [ -n "$text" ]; then
            python3 "$PROJECT_DIR/scripts/hallucination_guard.py" scan --text "$text"
        else
            log_error "文本不能为空"
            exit 1
        fi
        ;;
    2)
        echo ""
        log_info "启动交互式监控模式..."
        log_info "输入 'quit' 或 'exit' 退出"
        echo ""
        
        while true; do
            read -p "请输入文本 (> ): " input
            
            if [ "$input" = "quit" ] || [ "$input" = "exit" ]; then
                log_info "退出监控模式"
                break
            fi
            
            if [ -z "$input" ]; then
                continue
            fi
            
            python3 "$PROJECT_DIR/scripts/hallucination_guard.py" scan --text "$input"
            echo ""
        done
        ;;
    3)
        echo ""
        python3 "$PROJECT_DIR/scripts/hallucination_guard.py" test
        ;;
    4)
        echo ""
        python3 "$PROJECT_DIR/scripts/hallucination_guard.py" status
        ;;
    5)
        log_info "退出"
        exit 0
        ;;
    *)
        log_error "无效选项"
        exit 1
        ;;
esac

echo ""
log_success "Hallucination Guard 运行完成"
