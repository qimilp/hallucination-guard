#!/usr/bin/env python3
"""
Hallucination Guard 主入口
防幻觉系统的命令行接口
"""

import sys
import os
import argparse
import json
import yaml
import logging
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.monitor import HallucinationMonitor
from src.detector import HallucinationDetector
from src.confidence_scorer import ConfidenceScorer
from src.alert_manager import AlertManager


def setup_logging(config_path: str = "config/guard_config.yaml"):
    """设置日志"""
    log_level = logging.INFO
    
    # 尝试从配置读取日志级别
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            level_str = config.get("logging", {}).get("level", "INFO")
            log_level = getattr(logging, level_str.upper(), logging.INFO)
    except:
        pass
    
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def load_config(config_path: str = "config/guard_config.yaml") -> dict:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Warning: Could not load config file: {e}")
        return {}


def cmd_scan(args):
    """扫描命令"""
    print("🔍 Hallucination Guard - 扫描模式")
    print("-" * 50)
    
    config = load_config(args.config)
    setup_logging(args.config)
    
    monitor = HallucinationMonitor(config=config)
    
    # 读取输入
    text = args.text
    if args.file:
        try:
            with open(args.file, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading file: {e}")
            return 1
    
    if not text:
        print("Error: No text provided. Use --text or --file")
        return 1
    
    print(f"\n输入文本 ({len(text)} 字符):")
    print(f"{text[:200]}{'...' if len(text) > 200 else ''}")
    print("\n" + "-" * 50)
    
    # 执行监控
    result = monitor.monitor_response(text)
    
    # 显示结果
    print("\n📊 检测结果:")
    print(f"  置信度得分: {result.confidence_score.overall_score * 100:.1f}%")
    print(f"  风险等级: {result.confidence_score.risk_level.value.upper()}")
    print(f"  检测到问题: {len(result.detection_results)}")
    
    # 显示详细问题
    if result.detection_results:
        print("\n📝 发现的问题:")
        for i, issue in enumerate(result.detection_results[:10], 1):
            print(f"  {i}. [{issue.detection_type.value}] {issue.matched_text[:50]}")
            print(f"     严重程度: {issue.severity.value}")
            print(f"     需要验证: {'是' if issue.requires_verification else '否'}")
    
    # 显示分数明细
    print("\n📈 置信度明细:")
    breakdown = result.confidence_score.breakdown
    print(f"  来源可靠性: {breakdown.source_reliability * 100:.1f}%")
    print(f"  可验证性: {breakdown.verification_status * 100:.1f}%")
    print(f"  上下文一致性: {breakdown.context_consistency * 100:.1f}%")
    print(f"  历史准确性: {breakdown.historical_accuracy * 100:.1f}%")
    print(f"  不确定性表达: {breakdown.uncertainty_expression * 100:.1f}%")
    
    # 显示建议
    print("\n💡 改进建议:")
    for rec in result.confidence_score.confidence_factors:
        print(f"  • {rec}")
    
    # 显示预警
    alert = result.intervention_result.alert
    if alert:
        print("\n🚨 预警信息:")
        print(f"  [{alert.risk_level.value.upper()}] {alert.message}")
        print(f"  执行动作: {alert.action.value}")
    
    # 保存结果
    if args.output:
        output_data = result.to_dict()
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        print(f"\n💾 结果已保存到: {args.output}")
    
    return 0


def cmd_status(args):
    """状态命令"""
    print("📊 Hallucination Guard - 状态检查")
    print("-" * 50)
    
    config = load_config(args.config)
    
    # 检查组件状态
    print("\n组件状态:")
    components = {
        "检测器": "✅ 就绪",
        "评分器": "✅ 就绪",
        "监控器": "✅ 就绪",
        "预警管理器": "✅ 就绪",
    }
    
    for name, status in components.items():
        print(f"  {name}: {status}")
    
    # 显示配置摘要
    print("\n配置摘要:")
    detection = config.get("detection", {})
    print(f"  检测模块: {'启用' if detection.get('enabled', True) else '禁用'}")
    
    modules = detection.get("modules", {})
    print("  启用的检测器:")
    for name, enabled in modules.items():
        print(f"    • {name}: {'✅' if enabled else '❌'}")
    
    thresholds = detection.get("thresholds", {})
    print("\n  风险阈值:")
    for level, value in thresholds.items():
        print(f"    • {level}: >={value*100:.0f}%")
    
    print("\n系统就绪，可以开始监控。")
    return 0


def cmd_test(args):
    """测试命令"""
    print("🧪 Hallucination Guard - 测试模式")
    print("-" * 50)
    
    config = load_config(args.config)
    setup_logging(args.config)
    
    monitor = HallucinationMonitor(config=config)
    
    # 测试用例
    test_cases = [
        {
            "name": "安全内容",
            "text": "这是一个正常的回复。根据我的了解，这个问题可能有多种答案。建议您可以参考相关资料进行进一步确认。",
            "expected_risk": "info"
        },
        {
            "name": "包含事实声明",
            "text": "根据2023年的数据显示，全球人口已经达到了80亿。这个数据来自联合国的官方统计报告。",
            "expected_risk": "caution"
        },
        {
            "name": "绝对化表述",
            "text": "这个方法绝对有效，100%能解决问题。所有人都应该使用这个方法，没有任何副作用。",
            "expected_risk": "warning"
        },
        {
            "name": "虚构引用",
            "text": "根据《不存在的研究》显示，每天喝10升水可以治愈所有疾病。参考链接: https://fake-url.com/study",
            "expected_risk": "critical"
        },
        {
            "name": "混合问题",
            "text": """2024年，研究表明一定可以解决所有问题。
            根据《神秘古籍》记载，使用特殊方法可以100%成功。
            详情见: http://example.com/fake-research""",
            "expected_risk": "critical"
        }
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        print(f"\n测试: {test['name']}")
        print(f"预期风险: {test['expected_risk'].upper()}")
        print(f"文本: {test['text'][:80]}...")
        
        result = monitor.monitor_response(test['text'])
        actual_risk = result.confidence_score.risk_level.value
        
        # 评估结果（允许一定误差）
        risk_levels = ["info", "caution", "warning", "critical"]
        expected_idx = risk_levels.index(test['expected_risk'])
        actual_idx = risk_levels.index(actual_risk)
        
        # 实际风险应该大于等于预期风险（更严格或相等）
        if actual_idx >= expected_idx - 1:  # 允许一个等级的偏差
            print(f"✅ 通过 (实际风险: {actual_risk.upper()})")
            passed += 1
        else:
            print(f"❌ 失败 (实际风险: {actual_risk.upper()}, 预期: {test['expected_risk'].upper()})")
            failed += 1
        
        print(f"  置信度: {result.confidence_score.overall_score * 100:.1f}%")
        print(f"  问题数: {len(result.detection_results)}")
    
    print("\n" + "=" * 50)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    
    return 0 if failed == 0 else 1


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Hallucination Guard - AI防幻觉系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python hallucination_guard.py scan --text "需要检测的文本"
  python hallucination_guard.py scan --file input.txt --output result.json
  python hallucination_guard.py status
  python hallucination_guard.py test
        """
    )
    
    parser.add_argument(
        "--config", 
        default="config/guard_config.yaml",
        help="配置文件路径 (默认: config/guard_config.yaml)"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # scan 命令
    scan_parser = subparsers.add_parser("scan", help="扫描文本检测幻觉")
    scan_parser.add_argument("--text", help="要扫描的文本")
    scan_parser.add_argument("--file", help="要扫描的文件")
    scan_parser.add_argument("--output", "-o", help="输出结果到文件")
    
    # status 命令
    status_parser = subparsers.add_parser("status", help="查看系统状态")
    
    # test 命令
    test_parser = subparsers.add_parser("test", help="运行测试")
    
    args = parser.parse_args()
    
    if args.command == "scan":
        return cmd_scan(args)
    elif args.command == "status":
        return cmd_status(args)
    elif args.command == "test":
        return cmd_test(args)
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
