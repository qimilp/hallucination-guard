"""
实时监控器
监控AI回复流并协调检测和干预
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime

from src.detector import HallucinationDetector, DetectionResult
from src.confidence_scorer import ConfidenceScorer, ConfidenceScore
from src.alert_manager import AlertManager, InterventionResult
from src.intervention import InterventionHandler

logger = logging.getLogger(__name__)


@dataclass
class MonitoringResult:
    """监控结果数据类"""
    original_text: str
    final_text: str
    confidence_score: ConfidenceScore
    detection_results: List[DetectionResult]
    intervention_result: InterventionResult
    timestamp: datetime
    blocked: bool
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "original_text": self.original_text,
            "final_text": self.final_text,
            "confidence_score": self.confidence_score.to_dict(),
            "detection_results": [r.to_dict() for r in self.detection_results],
            "intervention_result": self.intervention_result.to_dict(),
            "timestamp": self.timestamp.isoformat(),
            "blocked": self.blocked
        }


class HallucinationMonitor:
    """
    幻觉监控器
    协调检测器、评分器和干预系统
    """
    
    def __init__(
        self,
        detector: Optional[HallucinationDetector] = None,
        scorer: Optional[ConfidenceScorer] = None,
        alert_manager: Optional[AlertManager] = None,
        intervention_handler: Optional[InterventionHandler] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化监控器
        
        Args:
            detector: 幻觉检测器实例
            scorer: 置信度评分器实例
            alert_manager: 预警管理器实例
            intervention_handler: 干预处理器实例
            config: 配置字典
        """
        self.config = config or {}
        
        # 初始化各组件
        self.detector = detector or HallucinationDetector(
            self.config.get("detection", {})
        )
        self.scorer = scorer or ConfidenceScorer(
            self.config.get("scoring", {}).get("weights")
        )
        self.alert_manager = alert_manager or AlertManager(
            self.config.get("intervention", {}).get("strategies")
        )
        self.intervention_handler = intervention_handler or InterventionHandler()
        
        # 历史记录
        self.history: List[Dict[str, Any]] = []
        self.max_history = self.config.get("max_history", 100)
        
        # 会话统计
        self.session_stats = {
            "total_checked": 0,
            "total_blocked": 0,
            "risk_distribution": {}
        }
        
        logger.info("HallucinationMonitor initialized")
    
    def monitor_response(
        self,
        text: str,
        context: Optional[Dict[str, Any]] = None,
        context_id: Optional[str] = None
    ) -> MonitoringResult:
        """
        监控单个AI回复
        
        Args:
            text: AI回复文本
            context: 上下文信息
            context_id: 上下文ID（用于重试追踪）
            
        Returns:
            监控结果
        """
        context = context or {}
        timestamp = datetime.now()
        
        logger.debug(f"Monitoring response (context: {context_id})")
        
        # Step 1: 幻觉检测
        detection_results = self.detector.detect(text)
        
        # Step 2: 检查上下文偏离
        history = context.get("history", [])
        context_deviation = self.detector.check_context_deviation(text, history)
        if context_deviation:
            detection_results.append(context_deviation)
        
        # Step 3: 置信度评分
        confidence_score = self.scorer.score(text, detection_results, context)
        
        # Step 4: 执行干预
        intervention_result = self.intervention_handler.handle(
            text, confidence_score, context_id
        )
        
        # Step 5: 确定最终文本
        if intervention_result.should_block:
            final_text = ""
            blocked = True
        elif intervention_result.modified_text:
            final_text = intervention_result.modified_text
            blocked = False
        else:
            final_text = text
            blocked = False
        
        # Step 6: 构建结果
        result = MonitoringResult(
            original_text=text,
            final_text=final_text,
            confidence_score=confidence_score,
            detection_results=detection_results,
            intervention_result=intervention_result,
            timestamp=timestamp,
            blocked=blocked
        )
        
        # Step 7: 更新历史
        self._update_history(result)
        
        # Step 8: 更新统计
        self._update_stats(result)
        
        logger.info(
            f"Monitoring complete: score={confidence_score.overall_score:.2f}, "
            f"risk={confidence_score.risk_level.value}, blocked={blocked}"
        )
        
        return result
    
    def batch_monitor(
        self,
        texts: List[str],
        context: Optional[Dict[str, Any]] = None
    ) -> List[MonitoringResult]:
        """
        批量监控多个回复
        
        Args:
            texts: 文本列表
            context: 上下文信息
            
        Returns:
            监控结果列表
        """
        results = []
        for i, text in enumerate(texts):
            context_id = f"batch_{i}"
            result = self.monitor_response(text, context, context_id)
            results.append(result)
        
        return results
    
    def _update_history(self, result: MonitoringResult):
        """更新历史记录"""
        self.history.append(result.to_dict())
        
        # 限制历史长度
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
    
    def _update_stats(self, result: MonitoringResult):
        """更新统计信息"""
        self.session_stats["total_checked"] += 1
        
        if result.blocked:
            self.session_stats["total_blocked"] += 1
        
        risk_level = result.confidence_score.risk_level.value
        self.session_stats["risk_distribution"][risk_level] = \
            self.session_stats["risk_distribution"].get(risk_level, 0) + 1
    
    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        获取监控历史
        
        Args:
            limit: 返回数量限制
            
        Returns:
            历史记录列表
        """
        return self.history[-limit:]
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = self.session_stats.copy()
        
        # 计算准确率相关统计
        if stats["total_checked"] > 0:
            stats["block_rate"] = stats["total_blocked"] / stats["total_checked"]
        else:
            stats["block_rate"] = 0.0
        
        # 添加预警管理器的统计
        stats["alert_stats"] = self.alert_manager.get_statistics()
        
        return stats
    
    def reset_stats(self):
        """重置统计信息"""
        self.session_stats = {
            "total_checked": 0,
            "total_blocked": 0,
            "risk_distribution": {}
        }
        logger.info("Session statistics reset")
    
    def quick_check(self, text: str) -> Dict[str, Any]:
        """
        快速检查（简化版）
        
        Args:
            text: 要检查的文本
            
        Returns:
            简化检查结果
        """
        # 只进行检测和评分，不执行干预
        detection_results = self.detector.detect(text)
        confidence_score = self.scorer.score(text, detection_results, {})
        
        return {
            "confidence_score": confidence_score.overall_score,
            "risk_level": confidence_score.risk_level.value,
            "issues_count": len(detection_results),
            "requires_verification": sum(
                1 for r in detection_results if r.requires_verification
            )
        }
