"""
预警管理器
处理检测结果的预警级别和响应
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from src.confidence_scorer import RiskLevel

logger = logging.getLogger(__name__)


class AlertAction(Enum):
    """预警行动枚举"""
    PASS = "pass"                   # 正常通过
    ADD_DISCLAIMER = "add_disclaimer"  # 添加免责声明
    ADD_WARNING = "add_warning"     # 添加警告
    BLOCK_AND_RETRY = "block_and_retry"  # 阻止并重新生成
    ESCALATE = "escalate"           # 升级处理


@dataclass
class Alert:
    """预警数据类"""
    id: str
    timestamp: datetime
    risk_level: RiskLevel
    action: AlertAction
    message: str
    details: Dict[str, Any]
    handled: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "risk_level": self.risk_level.value,
            "action": self.action.value,
            "message": self.message,
            "details": self.details,
            "handled": self.handled
        }


@dataclass
class InterventionResult:
    """干预结果数据类"""
    should_block: bool
    modified_text: Optional[str]
    alert: Alert
    reason: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "should_block": self.should_block,
            "modified_text": self.modified_text,
            "alert": self.alert.to_dict(),
            "reason": self.reason
        }


class AlertManager:
    """
    预警管理器
    根据风险等级生成预警并决定干预策略
    """
    
    # 默认干预策略配置
    DEFAULT_STRATEGIES = {
        RiskLevel.INFO: {
            "action": AlertAction.PASS,
            "template": None,
            "block": False
        },
        RiskLevel.CAUTION: {
            "action": AlertAction.ADD_DISCLAIMER,
            "template": "⚠️ 注意：此信息未经完全验证，建议您进一步核实。",
            "block": False
        },
        RiskLevel.WARNING: {
            "action": AlertAction.ADD_WARNING,
            "template": "⚠️ 警告：检测到潜在不准确信息，以下内容可能包含错误，请谨慎参考。",
            "block": False
        },
        RiskLevel.CRITICAL: {
            "action": AlertAction.BLOCK_AND_RETRY,
            "template": "🛑 严重警告：检测到高风险幻觉，已阻止发送。",
            "block": True,
            "max_retries": 3
        }
    }
    
    def __init__(self, strategies: Optional[Dict[RiskLevel, Dict]] = None):
        """
        初始化预警管理器
        
        Args:
            strategies: 自定义干预策略配置
        """
        self.strategies = strategies or self.DEFAULT_STRATEGIES
        self.alert_history: List[Alert] = []
        self.retry_count: Dict[str, int] = {}
        logger.info("AlertManager initialized")
    
    def create_alert(
        self, 
        risk_level: RiskLevel,
        message: str,
        details: Dict[str, Any]
    ) -> Alert:
        """
        创建预警
        
        Args:
            risk_level: 风险等级
            message: 预警消息
            details: 详细信息
            
        Returns:
            预警对象
        """
        import uuid
        
        alert = Alert(
            id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(),
            risk_level=risk_level,
            action=self.strategies[risk_level]["action"],
            message=message,
            details=details
        )
        
        self.alert_history.append(alert)
        logger.info(f"Alert created: {alert.id} - {risk_level.value}")
        
        return alert
    
    def process_response(
        self,
        text: str,
        risk_level: RiskLevel,
        score_details: Dict[str, Any],
        context_id: Optional[str] = None
    ) -> InterventionResult:
        """
        处理AI回复，决定干预策略
        
        Args:
            text: 原始回复文本
            risk_level: 风险等级
            score_details: 评分详情
            context_id: 上下文ID（用于重试追踪）
            
        Returns:
            干预结果
        """
        strategy = self.strategies.get(risk_level, self.strategies[RiskLevel.INFO])
        
        # 创建预警
        alert = self.create_alert(
            risk_level=risk_level,
            message=self._generate_alert_message(risk_level, score_details),
            details=score_details
        )
        
        # 根据策略执行干预
        if strategy["action"] == AlertAction.PASS:
            return self._handle_pass(text, alert)
        
        elif strategy["action"] == AlertAction.ADD_DISCLAIMER:
            return self._handle_add_disclaimer(text, alert, strategy)
        
        elif strategy["action"] == AlertAction.ADD_WARNING:
            return self._handle_add_warning(text, alert, strategy)
        
        elif strategy["action"] == AlertAction.BLOCK_AND_RETRY:
            return self._handle_block_and_retry(text, alert, strategy, context_id)
        
        else:
            logger.warning(f"Unknown action: {strategy['action']}")
            return self._handle_pass(text, alert)
    
    def _generate_alert_message(
        self, 
        risk_level: RiskLevel, 
        score_details: Dict[str, Any]
    ) -> str:
        """生成预警消息"""
        concerns = score_details.get("concerns", [])
        
        if risk_level == RiskLevel.CRITICAL:
            return f"检测到严重幻觉风险。{concerns[0] if concerns else ''}"
        elif risk_level == RiskLevel.WARNING:
            return f"检测到潜在不准确信息。{concerns[0] if concerns else ''}"
        elif risk_level == RiskLevel.CAUTION:
            return "信息需要进一步核实。"
        else:
            return "信息正常。"
    
    def _handle_pass(self, text: str, alert: Alert) -> InterventionResult:
        """处理正常通过"""
        alert.handled = True
        return InterventionResult(
            should_block=False,
            modified_text=None,
            alert=alert,
            reason="Risk level is INFO, no intervention needed"
        )
    
    def _handle_add_disclaimer(
        self, 
        text: str, 
        alert: Alert, 
        strategy: Dict
    ) -> InterventionResult:
        """处理添加免责声明"""
        template = strategy.get("template", "")
        modified_text = f"{text}\n\n{template}"
        
        alert.handled = True
        return InterventionResult(
            should_block=False,
            modified_text=modified_text,
            alert=alert,
            reason="Added disclaimer for CAUTION level"
        )
    
    def _handle_add_warning(
        self, 
        text: str, 
        alert: Alert, 
        strategy: Dict
    ) -> InterventionResult:
        """处理添加警告"""
        template = strategy.get("template", "")
        modified_text = f"{template}\n\n{text}"
        
        alert.handled = True
        return InterventionResult(
            should_block=False,
            modified_text=modified_text,
            alert=alert,
            reason="Added warning for WARNING level"
        )
    
    def _handle_block_and_retry(
        self, 
        text: str, 
        alert: Alert, 
        strategy: Dict,
        context_id: Optional[str]
    ) -> InterventionResult:
        """处理阻止并重试"""
        max_retries = strategy.get("max_retries", 3)
        
        if context_id:
            current_retries = self.retry_count.get(context_id, 0)
            
            if current_retries < max_retries:
                self.retry_count[context_id] = current_retries + 1
                logger.info(f"Blocking response, retry {current_retries + 1}/{max_retries}")
                
                return InterventionResult(
                    should_block=True,
                    modified_text=None,
                    alert=alert,
                    reason=f"CRITICAL risk detected, blocking for retry ({current_retries + 1}/{max_retries})"
                )
            else:
                # 超过重试次数，允许通过但添加严重警告
                logger.warning(f"Max retries ({max_retries}) exceeded, allowing with severe warning")
                template = "🛑 严重警告：多次检测到高风险内容，以下信息可能极不准确："
                modified_text = f"{template}\n\n{text}\n\n⚠️ 强烈建议：请勿依赖以上信息，请从其他来源核实。"
                
                alert.action = AlertAction.ESCALATE
                alert.handled = True
                
                return InterventionResult(
                    should_block=False,
                    modified_text=modified_text,
                    alert=alert,
                    reason="Max retries exceeded, escalating to human review"
                )
        else:
            # 无上下文ID，直接阻止
            return InterventionResult(
                should_block=True,
                modified_text=None,
                alert=alert,
                reason="CRITICAL risk detected, blocking without context"
            )
    
    def get_alert_history(
        self, 
        risk_level: Optional[RiskLevel] = None,
        limit: int = 100
    ) -> List[Alert]:
        """
        获取预警历史
        
        Args:
            risk_level: 按风险等级筛选
            limit: 返回数量限制
            
        Returns:
            预警列表
        """
        alerts = self.alert_history
        
        if risk_level:
            alerts = [a for a in alerts if a.risk_level == risk_level]
        
        return alerts[-limit:]
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取预警统计信息"""
        stats = {
            "total_alerts": len(self.alert_history),
            "by_risk_level": {},
            "handled_count": sum(1 for a in self.alert_history if a.handled),
            "recent_alerts": len([a for a in self.alert_history 
                                  if (datetime.now() - a.timestamp).days < 1])
        }
        
        for level in RiskLevel:
            count = sum(1 for a in self.alert_history if a.risk_level == level)
            stats["by_risk_level"][level.value] = count
        
        return stats
    
    def reset_retry_count(self, context_id: str):
        """重置重试计数"""
        if context_id in self.retry_count:
            del self.retry_count[context_id]
