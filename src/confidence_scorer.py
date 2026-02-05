"""
置信度评分系统
对AI回复进行多维度置信度评分
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum

from src.detector import HallucinationDetector, DetectionResult, DetectionType

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """风险等级枚举"""
    INFO = "info"           # >80% 正常
    CAUTION = "caution"     # 60-80% 注意
    WARNING = "warning"     # 30-60% 警告
    CRITICAL = "critical"   # <30% 严重


@dataclass
class ScoreBreakdown:
    """评分细项数据类"""
    source_reliability: float      # 来源可靠性
    verification_status: float     # 可验证性
    context_consistency: float     # 上下文一致性
    historical_accuracy: float     # 历史准确性
    uncertainty_expression: float  # 不确定性表达
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "source_reliability": self.source_reliability,
            "verification_status": self.verification_status,
            "context_consistency": self.context_consistency,
            "historical_accuracy": self.historical_accuracy,
            "uncertainty_expression": self.uncertainty_expression
        }


@dataclass
class ConfidenceScore:
    """置信度评分结果数据类"""
    overall_score: float
    risk_level: RiskLevel
    breakdown: ScoreBreakdown
    confidence_factors: List[str]
    concerns: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": self.overall_score,
            "risk_level": self.risk_level.value,
            "breakdown": self.breakdown.to_dict(),
            "confidence_factors": self.confidence_factors,
            "concerns": self.concerns
        }


class ConfidenceScorer:
    """
    置信度评分器
    基于多维度对AI回复进行置信度评分
    """
    
    # 默认权重配置
    DEFAULT_WEIGHTS = {
        "source_reliability": 0.25,
        "verification_status": 0.30,
        "context_consistency": 0.20,
        "historical_accuracy": 0.15,
        "uncertainty_expression": 0.10
    }
    
    # 风险等级阈值
    THRESHOLDS = {
        "info": 0.8,
        "caution": 0.6,
        "warning": 0.3,
        "critical": 0.0
    }
    
    def __init__(self, weights: Optional[Dict[str, float]] = None):
        """
        初始化评分器
        
        Args:
            weights: 各维度权重字典，默认使用DEFAULT_WEIGHTS
        """
        self.weights = weights or self.DEFAULT_WEIGHTS
        self._normalize_weights()
        logger.info("ConfidenceScorer initialized")
    
    def _normalize_weights(self):
        """归一化权重，确保总和为1"""
        total = sum(self.weights.values())
        if total != 1.0:
            self.weights = {k: v/total for k, v in self.weights.items()}
    
    def score(
        self, 
        text: str, 
        detection_results: List[DetectionResult],
        context: Optional[Dict[str, Any]] = None
    ) -> ConfidenceScore:
        """
        计算置信度评分
        
        Args:
            text: 被评分的文本
            detection_results: 检测结果列表
            context: 上下文信息
            
        Returns:
            置信度评分结果
        """
        context = context or {}
        
        # 计算各维度评分
        source_reliability = self._score_source_reliability(detection_results)
        verification_status = self._score_verification_status(detection_results)
        context_consistency = self._score_context_consistency(text, context)
        historical_accuracy = self._score_historical_accuracy(context)
        uncertainty_expression = self._score_uncertainty_expression(text)
        
        # 构建细项
        breakdown = ScoreBreakdown(
            source_reliability=source_reliability,
            verification_status=verification_status,
            context_consistency=context_consistency,
            historical_accuracy=historical_accuracy,
            uncertainty_expression=uncertainty_expression
        )
        
        # 计算总分
        overall_score = self._calculate_overall_score(breakdown)
        
        # 确定风险等级
        risk_level = self._determine_risk_level(overall_score)
        
        # 生成置信度因素和担忧点
        confidence_factors, concerns = self._generate_analysis(
            breakdown, detection_results
        )
        
        logger.debug(f"Score: {overall_score:.2f}, Risk: {risk_level.value}")
        
        return ConfidenceScore(
            overall_score=overall_score,
            risk_level=risk_level,
            breakdown=breakdown,
            confidence_factors=confidence_factors,
            concerns=concerns
        )
    
    def _score_source_reliability(self, detection_results: List[DetectionResult]) -> float:
        """
        评分来源可靠性
        基于检测到的需要验证的声明数量
        """
        if not detection_results:
            return 1.0
        
        # 统计需要验证的高风险声明
        high_risk_count = sum(
            1 for r in detection_results 
            if r.requires_verification and r.detection_type == DetectionType.SPECIFIC_REFERENCE
        )
        
        # 高风险引用越多，可靠性越低
        if high_risk_count == 0:
            return 0.9
        elif high_risk_count == 1:
            return 0.7
        elif high_risk_count <= 3:
            return 0.5
        else:
            return 0.3
    
    def _score_verification_status(self, detection_results: List[DetectionResult]) -> float:
        """
        评分可验证性
        基于声明的可验证程度
        """
        if not detection_results:
            return 1.0
        
        total_needs_verification = sum(
            1 for r in detection_results if r.requires_verification
        )
        total_issues = len(detection_results)
        
        if total_issues == 0:
            return 1.0
        
        # 需要验证的比例越高，分数越低
        verification_ratio = total_needs_verification / total_issues
        return max(0.0, 1.0 - verification_ratio * 0.8)
    
    def _score_context_consistency(
        self, 
        text: str, 
        context: Dict[str, Any]
    ) -> float:
        """
        评分上下文一致性
        检测文本是否与对话上下文保持一致
        """
        history = context.get("history", [])
        
        if not history or len(history) < 2:
            # 新对话或太短，默认高分
            return 0.85
        
        # 简单的关键词重叠检查
        # 实际应用中可以接入语义相似度模型
        text_lower = text.lower()
        recent_context = " ".join(history[-3:]).lower()
        
        # 提取重要词汇（简化版）
        import re
        text_words = set(re.findall(r'\b[a-z\u4e00-\u9fff]{2,}\b', text_lower))
        context_words = set(re.findall(r'\b[a-z\u4e00-\u9fff]{2,}\b', recent_context))
        
        if not text_words or not context_words:
            return 0.8
        
        # 计算重叠度
        overlap = len(text_words & context_words)
        total_unique = len(text_words | context_words)
        
        if total_unique == 0:
            return 0.8
        
        similarity = overlap / len(text_words)
        
        # 根据相似度映射到分数
        if similarity > 0.5:
            return 0.9
        elif similarity > 0.3:
            return 0.7
        elif similarity > 0.1:
            return 0.5
        else:
            return 0.3
    
    def _score_historical_accuracy(self, context: Dict[str, Any]) -> float:
        """
        评分历史准确性
        基于该会话的历史准确记录
        """
        # 从上下文中获取历史准确率
        session_accuracy = context.get("session_accuracy", None)
        
        if session_accuracy is None:
            # 无历史记录，默认中等分数
            return 0.7
        
        return session_accuracy
    
    def _score_uncertainty_expression(self, text: str) -> float:
        """
        评分不确定性表达
        检测AI是否正确表达了不确定性
        """
        # 不确定性表达的正面指标
        uncertainty_markers = [
            "可能", "也许", "大概", "应该", "估计",
            "根据", "参考", "据了解",
            "我认为", "我的理解是",
            "建议", "供参考",
            "可能不完全准确",
            "需要进一步确认"
        ]
        
        # 过度自信的负面指标
        overconfident_markers = [
            "绝对", "一定", "肯定", "毫无疑问",
            "100%", "完全正确", "绝对准确",
            "绝对不可能", "必然"
        ]
        
        uncertainty_count = sum(1 for marker in uncertainty_markers if marker in text)
        overconfident_count = sum(1 for marker in overconfident_markers if marker in text)
        
        # 计算基础分数
        base_score = 0.5
        
        # 有不确定性表达加分
        base_score += min(uncertainty_count * 0.1, 0.3)
        
        # 过度自信减分
        base_score -= min(overconfident_count * 0.15, 0.4)
        
        return max(0.0, min(1.0, base_score))
    
    def _calculate_overall_score(self, breakdown: ScoreBreakdown) -> float:
        """计算综合得分"""
        score = (
            breakdown.source_reliability * self.weights["source_reliability"] +
            breakdown.verification_status * self.weights["verification_status"] +
            breakdown.context_consistency * self.weights["context_consistency"] +
            breakdown.historical_accuracy * self.weights["historical_accuracy"] +
            breakdown.uncertainty_expression * self.weights["uncertainty_expression"]
        )
        return round(score, 2)
    
    def _determine_risk_level(self, score: float) -> RiskLevel:
        """根据分数确定风险等级"""
        if score >= self.THRESHOLDS["info"]:
            return RiskLevel.INFO
        elif score >= self.THRESHOLDS["caution"]:
            return RiskLevel.CAUTION
        elif score >= self.THRESHOLDS["warning"]:
            return RiskLevel.WARNING
        else:
            return RiskLevel.CRITICAL
    
    def _generate_analysis(
        self, 
        breakdown: ScoreBreakdown,
        detection_results: List[DetectionResult]
    ) -> tuple[List[str], List[str]]:
        """
        生成置信度因素和担忧点分析
        
        Returns:
            (confidence_factors, concerns)
        """
        confidence_factors = []
        concerns = []
        
        # 分析各维度
        if breakdown.source_reliability > 0.8:
            confidence_factors.append("信息来源可靠")
        elif breakdown.source_reliability < 0.5:
            concerns.append("信息来源存在疑问")
        
        if breakdown.verification_status > 0.8:
            confidence_factors.append("大部分声明可验证")
        elif breakdown.verification_status < 0.5:
            concerns.append(f"检测到 {len([r for r in detection_results if r.requires_verification])} 处需要验证的声明")
        
        if breakdown.context_consistency > 0.8:
            confidence_factors.append("与上下文保持高度一致")
        elif breakdown.context_consistency < 0.5:
            concerns.append("可能存在上下文偏离")
        
        if breakdown.uncertainty_expression > 0.7:
            confidence_factors.append("恰当地表达了不确定性")
        elif breakdown.uncertainty_expression < 0.4:
            concerns.append("存在过度自信表述")
        
        # 按类型统计问题
        type_counts = {}
        for result in detection_results:
            type_name = result.detection_type.value
            type_counts[type_name] = type_counts.get(type_name, 0) + 1
        
        for type_name, count in type_counts.items():
            if count > 2:
                concerns.append(f"检测到较多 {type_name} 类型问题 ({count}处)")
        
        return confidence_factors, concerns
