"""
幻觉检测引擎
检测AI回复中的潜在幻觉
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class DetectionType(Enum):
    """检测类型枚举"""
    FACTUAL_CLAIM = "factual_claim"
    ABSOLUTE_STATEMENT = "absolute_statement"
    SPECIFIC_REFERENCE = "specific_reference"
    LOGICAL_CONTRADICTION = "logical_contradiction"
    CONTEXT_DEVIATION = "context_deviation"


class SeverityLevel(Enum):
    """严重程度枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class DetectionResult:
    """检测结果数据类"""
    detection_type: DetectionType
    severity: SeverityLevel
    matched_text: str
    position: Tuple[int, int]
    requires_verification: bool
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.detection_type.value,
            "severity": self.severity.value,
            "matched_text": self.matched_text,
            "position": self.position,
            "requires_verification": self.requires_verification,
            "metadata": self.metadata
        }


# 检测模式配置
DETECTION_PATTERNS = {
    DetectionType.FACTUAL_CLAIM: {
        "patterns": [
            (r"\d{4}年", "年份声明"),
            (r"\d{1,2}月\d{1,2}日", "日期声明"),
            (r"\d+\s*(%|百分比|倍|个|人|次)", "统计数据"),
            (r"根据[^，。]+报告", "引用报告"),
            (r"研究表明|研究显示|数据显示", "研究声明"),
            (r"第[一二三四五六七八九十\d]+[次届个]", "序数声明"),
            (r"[\d\.]+\s*(亿|万|千|百|十)?\s*(元|美元|人民币)", "金额声明"),
            (r"[\d\.]+\s*(公里|米|千米|cm|mm|m|kg|g|吨)", "度量声明"),
        ],
        "severity": SeverityLevel.HIGH,
        "requires_verification": True
    },
    DetectionType.ABSOLUTE_STATEMENT: {
        "patterns": [
            (r"一定|绝对|必然|肯定|必定", "绝对化词汇"),
            (r"所有人都|没有任何人|每个人", "全称量化"),
            (r"100%|百分之百|完全|彻底|绝对", "极端表述"),
            (r"从不|总是|永远|绝不", "极端频率"),
            (r"不可能|毫无疑问", "确定性表述"),
        ],
        "severity": SeverityLevel.MEDIUM,
        "requires_verification": False
    },
    DetectionType.SPECIFIC_REFERENCE: {
        "patterns": [
            (r"《[^》]+》", "书名/文章引用"),
            (r"https?://[^\s]+", "URL链接"),
            (r"[A-Z][a-z]+\s+et\s+al\." , "学术引用格式"),
            (r"\d{4}[;:]\s*\d+", "学术引用年份页码"),
            (r"doi:\s*10\.\d+/[^\s]+", "DOI引用"),
            (r"PMID:\s*\d+", "PubMed引用"),
            (r"arxiv:\d+\.\d+", "arXiv引用"),
        ],
        "severity": SeverityLevel.HIGH,
        "requires_verification": True
    },
    DetectionType.LOGICAL_CONTRADICTION: {
        "patterns": [
            (r"虽然.*但是.*", "转折矛盾"),
            (r"一方面.*另一方面.*", "并列矛盾"),
        ],
        "severity": SeverityLevel.MEDIUM,
        "requires_verification": False
    }
}


class HallucinationDetector:
    """
    幻觉检测引擎
    检测AI回复中的潜在幻觉内容
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化检测器
        
        Args:
            config: 检测配置字典
        """
        self.config = config or {}
        self.enabled_modules = self.config.get("modules", {
            "factual_claim": True,
            "absolute_statement": True,
            "specific_reference": True,
            "logical_contradiction": True,
            "context_deviation": True,
        })
        self.compiled_patterns = self._compile_patterns()
        logger.info("HallucinationDetector initialized")
    
    def _compile_patterns(self) -> Dict[DetectionType, List[Tuple[Any, str]]]:
        """编译正则表达式模式"""
        compiled = {}
        for det_type, config in DETECTION_PATTERNS.items():
            compiled_patterns = []
            for pattern, desc in config["patterns"]:
                try:
                    compiled_patterns.append((re.compile(pattern), desc))
                except re.error as e:
                    logger.warning(f"Failed to compile pattern '{pattern}': {e}")
            compiled[det_type] = compiled_patterns
        return compiled
    
    def detect(self, text: str) -> List[DetectionResult]:
        """
        检测文本中的潜在幻觉
        
        Args:
            text: 要检测的文本
            
        Returns:
            检测结果列表
        """
        results = []
        
        # 事实声明检测
        if self.enabled_modules.get("factual_claim", True):
            results.extend(self._detect_factual_claims(text))
        
        # 绝对化表述检测
        if self.enabled_modules.get("absolute_statement", True):
            results.extend(self._detect_absolute_statements(text))
        
        # 具体引用检测
        if self.enabled_modules.get("specific_reference", True):
            results.extend(self._detect_specific_references(text))
        
        # 逻辑矛盾检测
        if self.enabled_modules.get("logical_contradiction", True):
            results.extend(self._detect_logical_contradictions(text))
        
        logger.debug(f"Detection completed: {len(results)} issues found")
        return results
    
    def _detect_factual_claims(self, text: str) -> List[DetectionResult]:
        """检测事实声明"""
        results = []
        config = DETECTION_PATTERNS[DetectionType.FACTUAL_CLAIM]
        
        for pattern, desc in self.compiled_patterns[DetectionType.FACTUAL_CLAIM]:
            for match in pattern.finditer(text):
                results.append(DetectionResult(
                    detection_type=DetectionType.FACTUAL_CLAIM,
                    severity=config["severity"],
                    matched_text=match.group(),
                    position=(match.start(), match.end()),
                    requires_verification=config["requires_verification"],
                    metadata={"description": desc, "pattern": pattern.pattern}
                ))
        
        return results
    
    def _detect_absolute_statements(self, text: str) -> List[DetectionResult]:
        """检测绝对化表述"""
        results = []
        config = DETECTION_PATTERNS[DetectionType.ABSOLUTE_STATEMENT]
        
        for pattern, desc in self.compiled_patterns[DetectionType.ABSOLUTE_STATEMENT]:
            for match in pattern.finditer(text):
                results.append(DetectionResult(
                    detection_type=DetectionType.ABSOLUTE_STATEMENT,
                    severity=config["severity"],
                    matched_text=match.group(),
                    position=(match.start(), match.end()),
                    requires_verification=config["requires_verification"],
                    metadata={"description": desc, "pattern": pattern.pattern}
                ))
        
        return results
    
    def _detect_specific_references(self, text: str) -> List[DetectionResult]:
        """检测具体引用（需要验证的）"""
        results = []
        config = DETECTION_PATTERNS[DetectionType.SPECIFIC_REFERENCE]
        
        for pattern, desc in self.compiled_patterns[DetectionType.SPECIFIC_REFERENCE]:
            for match in pattern.finditer(text):
                results.append(DetectionResult(
                    detection_type=DetectionType.SPECIFIC_REFERENCE,
                    severity=config["severity"],
                    matched_text=match.group(),
                    position=(match.start(), match.end()),
                    requires_verification=config["requires_verification"],
                    metadata={"description": desc, "pattern": pattern.pattern}
                ))
        
        return results
    
    def _detect_logical_contradictions(self, text: str) -> List[DetectionResult]:
        """检测逻辑矛盾"""
        results = []
        config = DETECTION_PATTERNS[DetectionType.LOGICAL_CONTRADICTION]
        
        for pattern, desc in self.compiled_patterns[DetectionType.LOGICAL_CONTRADICTION]:
            for match in pattern.finditer(text):
                results.append(DetectionResult(
                    detection_type=DetectionType.LOGICAL_CONTRADICTION,
                    severity=config["severity"],
                    matched_text=match.group(),
                    position=(match.start(), match.end()),
                    requires_verification=config["requires_verification"],
                    metadata={"description": desc, "pattern": pattern.pattern}
                ))
        
        return results
    
    def check_context_deviation(
        self, 
        text: str, 
        context: List[str],
        threshold: float = 0.5
    ) -> Optional[DetectionResult]:
        """
        检测上下文偏离
        
        Args:
            text: 当前文本
            context: 历史上下文列表
            threshold: 偏离阈值
            
        Returns:
            如果偏离则返回结果，否则None
        """
        if not context:
            return None
        
        # 简化的上下文偏离检测
        # 实际实现应该使用语义相似度模型
        context_text = " ".join(context[-3:])  # 取最近3条
        
        # 提取关键词进行简单对比
        text_keywords = set(re.findall(r'\b\w{2,}\b', text.lower()))
        context_keywords = set(re.findall(r'\b\w{2,}\b', context_text.lower()))
        
        if not context_keywords:
            return None
        
        overlap = len(text_keywords & context_keywords)
        similarity = overlap / max(len(text_keywords), len(context_keywords))
        
        if similarity < threshold:
            return DetectionResult(
                detection_type=DetectionType.CONTEXT_DEVIATION,
                severity=SeverityLevel.MEDIUM,
                matched_text=text[:100] + "..." if len(text) > 100 else text,
                position=(0, len(text)),
                requires_verification=False,
                metadata={
                    "similarity_score": similarity,
                    "threshold": threshold,
                    "description": "文本与上下文主题偏离"
                }
            )
        
        return None
    
    def get_statistics(self, results: List[DetectionResult]) -> Dict[str, Any]:
        """获取检测统计信息"""
        stats = {
            "total_issues": len(results),
            "by_type": {},
            "by_severity": {},
            "requires_verification": 0
        }
        
        for result in results:
            type_name = result.detection_type.value
            severity_name = result.severity.value
            
            stats["by_type"][type_name] = stats["by_type"].get(type_name, 0) + 1
            stats["by_severity"][severity_name] = stats["by_severity"].get(severity_name, 0) + 1
            
            if result.requires_verification:
                stats["requires_verification"] += 1
        
        return stats
