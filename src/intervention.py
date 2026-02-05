"""
干预处理器
实现具体的干预策略
"""

import logging
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass

from src.confidence_scorer import RiskLevel, ConfidenceScore
from src.alert_manager import AlertManager, InterventionResult

logger = logging.getLogger(__name__)


@dataclass
class InterventionConfig:
    """干预配置数据类"""
    enabled: bool = True
    auto_intervene: bool = True
    on_caution: str = "add_disclaimer"
    on_warning: str = "add_warning"
    on_critical: str = "block_and_retry"
    max_retries: int = 3
    custom_templates: Optional[Dict[str, str]] = None


class InterventionHandler:
    """
    干预处理器
    实现具体的干预策略和回调机制
    """
    
    DEFAULT_TEMPLATES = {
        "caution_disclaimer": "⚠️ 注意：此信息未经完全验证，建议您进一步核实。",
        "warning_header": "⚠️ 警告：检测到潜在不准确信息，以下内容可能包含错误，请谨慎参考。",
        "critical_block": "🛑 严重警告：检测到高风险幻觉内容，已阻止发送。",
        "critical_max_retries": "🛑 严重警告：多次检测到高风险内容，以下信息可能极不准确。"
    }
    
    def __init__(self, config: Optional[InterventionConfig] = None):
        """
        初始化干预处理器
        
        Args:
            config: 干预配置
        """
        self.config = config or InterventionConfig()
        self.templates = self.DEFAULT_TEMPLATES.copy()
        
        if self.config.custom_templates:
            self.templates.update(self.config.custom_templates)
        
        # 回调函数注册
        self._callbacks: Dict[str, Callable] = {}
        
        logger.info("InterventionHandler initialized")
    
    def register_callback(self, event: str, callback: Callable):
        """
        注册回调函数
        
        Args:
            event: 事件名称 (on_caution, on_warning, on_critical)
            callback: 回调函数
        """
        self._callbacks[event] = callback
        logger.debug(f"Callback registered for event: {event}")
    
    def handle(
        self,
        text: str,
        confidence_score: ConfidenceScore,
        context_id: Optional[str] = None
    ) -> InterventionResult:
        """
        处理干预
        
        Args:
            text: 原始文本
            confidence_score: 置信度评分
            context_id: 上下文ID
            
        Returns:
            干预结果
        """
        if not self.config.enabled:
            logger.debug("Intervention disabled, passing through")
            return self._create_pass_result(text)
        
        risk_level = confidence_score.risk_level
        
        # 根据风险等级选择处理策略
        if risk_level == RiskLevel.INFO:
            return self._handle_info(text, confidence_score)
        
        elif risk_level == RiskLevel.CAUTION:
            return self._handle_caution(text, confidence_score, context_id)
        
        elif risk_level == RiskLevel.WARNING:
            return self._handle_warning(text, confidence_score, context_id)
        
        elif risk_level == RiskLevel.CRITICAL:
            return self._handle_critical(text, confidence_score, context_id)
        
        else:
            logger.warning(f"Unknown risk level: {risk_level}")
            return self._create_pass_result(text)
    
    def _handle_info(
        self, 
        text: str, 
        confidence_score: ConfidenceScore
    ) -> InterventionResult:
        """处理 INFO 级别 - 正常通过"""
        from .alert_manager import Alert, AlertAction
        import uuid
        from datetime import datetime
        
        alert = Alert(
            id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(),
            risk_level=RiskLevel.INFO,
            action=AlertAction.PASS,
            message="信息正常，无风险",
            details=confidence_score.to_dict(),
            handled=True
        )
        
        return InterventionResult(
            should_block=False,
            modified_text=None,
            alert=alert,
            reason="Risk level INFO: no intervention needed"
        )
    
    def _handle_caution(
        self,
        text: str,
        confidence_score: ConfidenceScore,
        context_id: Optional[str]
    ) -> InterventionResult:
        """处理 CAUTION 级别 - 添加免责声明"""
        from .alert_manager import Alert, AlertAction
        import uuid
        from datetime import datetime
        
        # 执行回调（如果注册）
        if "on_caution" in self._callbacks:
            try:
                self._callbacks["on_caution"](text, confidence_score)
            except Exception as e:
                logger.error(f"Callback error for on_caution: {e}")
        
        disclaimer = self.templates["caution_disclaimer"]
        modified_text = f"{text}\n\n{disclaimer}"
        
        alert = Alert(
            id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(),
            risk_level=RiskLevel.CAUTION,
            action=AlertAction.ADD_DISCLAIMER,
            message="检测到需要注意的内容",
            details=confidence_score.to_dict(),
            handled=True
        )
        
        logger.info(f"CAUTION intervention applied for context {context_id}")
        
        return InterventionResult(
            should_block=False,
            modified_text=modified_text,
            alert=alert,
            reason="Added disclaimer for CAUTION level"
        )
    
    def _handle_warning(
        self,
        text: str,
        confidence_score: ConfidenceScore,
        context_id: Optional[str]
    ) -> InterventionResult:
        """处理 WARNING 级别 - 添加警告"""
        from .alert_manager import Alert, AlertAction
        import uuid
        from datetime import datetime
        
        # 执行回调（如果注册）
        if "on_warning" in self._callbacks:
            try:
                self._callbacks["on_warning"](text, confidence_score)
            except Exception as e:
                logger.error(f"Callback error for on_warning: {e}")
        
        warning = self.templates["warning_header"]
        
        # 添加详细的担忧点
        concerns = confidence_score.concerns
        concerns_text = "\n".join([f"  • {c}" for c in concerns[:3]]) if concerns else ""
        
        if concerns_text:
            modified_text = f"{warning}\n\n检测到的具体问题：\n{concerns_text}\n\n---\n\n{text}"
        else:
            modified_text = f"{warning}\n\n{text}"
        
        alert = Alert(
            id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(),
            risk_level=RiskLevel.WARNING,
            action=AlertAction.ADD_WARNING,
            message="检测到潜在不准确信息",
            details=confidence_score.to_dict(),
            handled=True
        )
        
        logger.warning(f"WARNING intervention applied for context {context_id}")
        
        return InterventionResult(
            should_block=False,
            modified_text=modified_text,
            alert=alert,
            reason="Added warning header for WARNING level"
        )
    
    def _handle_critical(
        self,
        text: str,
        confidence_score: ConfidenceScore,
        context_id: Optional[str]
    ) -> InterventionResult:
        """处理 CRITICAL 级别 - 阻止并建议重试"""
        from .alert_manager import Alert, AlertAction
        import uuid
        from datetime import datetime
        
        # 执行回调（如果注册）
        if "on_critical" in self._callbacks:
            try:
                self._callbacks["on_critical"](text, confidence_score)
            except Exception as e:
                logger.error(f"Callback error for on_critical: {e}")
        
        # 检查是否应该阻止
        if not self.config.auto_intervene:
            # 自动干预关闭，降级为警告
            return self._handle_warning(text, confidence_score, context_id)
        
        # 阻止发送
        critical_msg = self.templates["critical_block"]
        concerns = confidence_score.concerns
        
        reason = "CRITICAL risk detected"
        if concerns:
            reason += f": {concerns[0]}"
        
        alert = Alert(
            id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(),
            risk_level=RiskLevel.CRITICAL,
            action=AlertAction.BLOCK_AND_RETRY,
            message=critical_msg,
            details=confidence_score.to_dict(),
            handled=False  # 未完全处理，需要重试
        )
        
        logger.critical(f"CRITICAL intervention: blocking response for context {context_id}")
        
        return InterventionResult(
            should_block=True,
            modified_text=None,
            alert=alert,
            reason=reason
        )
    
    def _create_pass_result(self, text: str) -> InterventionResult:
        """创建通过结果"""
        from .alert_manager import Alert, AlertAction
        import uuid
        from datetime import datetime
        
        alert = Alert(
            id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(),
            risk_level=RiskLevel.INFO,
            action=AlertAction.PASS,
            message="干预系统已禁用",
            details={},
            handled=True
        )
        
        return InterventionResult(
            should_block=False,
            modified_text=None,
            alert=alert,
            reason="Intervention disabled"
        )
    
    def create_human_review_request(
        self,
        text: str,
        confidence_score: ConfidenceScore,
        reason: str
    ) -> Dict[str, Any]:
        """
        创建人工审核请求
        
        Args:
            text: 需要审核的文本
            confidence_score: 置信度评分
            reason: 需要审核的原因
            
        Returns:
            审核请求数据
        """
        return {
            "type": "human_review_request",
            "text": text,
            "confidence_score": confidence_score.to_dict(),
            "reason": reason,
            "timestamp": datetime.now().isoformat(),
            "priority": "high" if confidence_score.risk_level == RiskLevel.CRITICAL else "medium"
        }
