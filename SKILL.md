# Hallucination Guard Skill

## 概述
Hallucination Guard 是一个 AI 防幻觉预警系统，用于实时检测、预警和干预 AI 的幻觉行为。

## 功能特性
- **实时检测**: 监控 AI 回复流，检测潜在幻觉
- **多维度分析**: 事实准确性、逻辑一致性、上下文偏离、虚构实体检测
- **置信度评分**: 基于多维度计算置信度，划分风险等级
- **分级预警**: INFO/CAUTION/WARNING/CRITICAL 四级预警
- **智能干预**: 根据风险等级执行不同干预策略
- **验证器**: 事实验证、引用验证、一致性检查

## 安装
```bash
cd /Users/qimilp/.openclaw/workspace/skills/hallucination-guard
pip install -r requirements.txt
```

## 使用方式

### 启动守护进程
```bash
./scripts/start_guard.sh
```

### 控制命令
```bash
# 检查状态
./scripts/guard_ctl.sh status

# 扫描文本
./scripts/guard_ctl.sh scan "这是一段需要检测的文本"

# 运行测试
./scripts/guard_ctl.sh test
```

### Python API
```python
from src.monitor import HallucinationMonitor

monitor = HallucinationMonitor()
result = monitor.monitor_response("AI回复内容", context={"history": []})

print(f"置信度: {result.confidence_score}")
print(f"风险等级: {result.risk_level}")
print(f"检测问题: {result.issues}")
```

## 配置
编辑 `config/guard_config.yaml` 自定义配置：
- 调整检测阈值
- 启用/禁用特定检测器
- 配置日志级别
- 设置干预策略

## 风险等级
| 等级 | 置信度 | 干预方式 |
|------|--------|----------|
| INFO | >80% | 正常通过 |
| CAUTION | 60-80% | 添加免责声明 |
| WARNING | 30-60% | 添加警告标记 |
| CRITICAL | <30% | 阻止并重新生成 |

## 依赖
- Python 3.10+
- pyyaml
- regex
- typing-extensions

## 作者
OpenClaw Skill Development Team
