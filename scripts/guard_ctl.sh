#!/bin/bash
# Hallucination Guard 控制脚本
# 用于控制防幻觉系统的命令行工具

set -e

# 获取脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
PYTHON_SCRIPT="$PROJECT_DIR/scripts/hallucination_guard.py"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 帮助信息
show_help() {
    cat << EOF
Hallucination Guard 控制脚本

用法: $0 <command> [options]

命令:
    scan <text>     扫描文本检测幻觉
    status          查看系统状态
    test            运行测试套件
    demo            运行演示示例
    help            显示此帮助信息

示例:
    $0 scan "这是一个需要检测的文本"
    $0 status
    $0 test
    $0 demo

配置文件: config/guard_config.yaml
日志目录: data/logs/
EOF
}

# 检查 Python 环境
check_python() {
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}错误: Python3 未安装${NC}"
        exit 1
    fi
}

# 显示 banner
show_banner() {
    echo -e "${CYAN}"
    echo "╔════════════════════════════════════════╗"
    echo "║     🛡️ Hallucination Guard 🛡️         ║"
    echo "║         AI 防幻觉系统 v1.0             ║"
    echo "╚════════════════════════════════════════╝"
    echo -e "${NC}"
}

# scan 命令
cmd_scan() {
    if [ -z "$1" ]; then
        echo -e "${RED}错误: 请提供要扫描的文本${NC}"
        echo "用法: $0 scan \"需要检测的文本\""
        exit 1
    fi
    
    echo -e "${BLUE}🔍 正在扫描...${NC}"
    python3 "$PYTHON_SCRIPT" scan --text "$1"
}

# status 命令
cmd_status() {
    show_banner
    python3 "$PYTHON_SCRIPT" status
}

# test 命令
cmd_test() {
    show_banner
    echo -e "${BLUE}🧪 运行测试套件...${NC}"
    python3 "$PYTHON_SCRIPT" test
}

# demo 命令
cmd_demo() {
    show_banner
    echo -e "${YELLOW}🎬 运行演示示例${NC}"
    echo ""
    
    examples=(
        "这是一个正常的回复。根据我的了解，这个问题可能有多种答案。"
        "根据2024年统计数据显示，全球互联网用户已经超过50亿。"
        "这个方法绝对有效，100%能解决问题，没有任何副作用。"
        "研究表明，每天喝8杯水一定可以预防所有疾病。参考《健康宝典》"
    )
    
    titles=(
        "示例 1: 正常内容"
        "示例 2: 包含事实声明"
        "示例 3: 绝对化表述"
        "示例 4: 虚构声明"
    )
    
    for i in "${!examples[@]}"; do
        echo -e "${CYAN}${titles[$i]}${NC}"
        echo "文本: ${examples[$i]}"
        echo ""
        python3 "$PYTHON_SCRIPT" scan --text "${examples[$i]}"
        echo ""
        echo -e "${YELLOW}────────────────────────────────────${NC}"
        echo ""
        sleep 1
    done
}

# 主函数
main() {
    check_python
    
    case "${1:-}" in
        scan)
            shift
            cmd_scan "$@"
            ;;
        status)
            cmd_status
            ;;
        test)
            cmd_test
            ;;
        demo)
            cmd_demo
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            show_banner
            show_help
            exit 1
            ;;
    esac
}

main "$@"
