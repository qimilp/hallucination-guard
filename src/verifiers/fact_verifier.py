"""
事实验证器
验证具体的事实声明
"""

import re
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class VerificationResult:
    """验证结果数据类"""
    is_verified: bool
    confidence: float
    sources: List[str]
    note: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_verified": self.is_verified,
            "confidence": self.confidence,
            "sources": self.sources,
            "note": self.note
        }


class FactVerifier:
    """
    事实验证器
    验证文本中的具体事实声明
    """
    
    def __init__(self, min_confidence: float = 0.7, timeout: int = 5):
        """
        初始化验证器
        
        Args:
            min_confidence: 最小置信度阈值
            timeout: 验证超时时间（秒）
        """
        self.min_confidence = min_confidence
        self.timeout = timeout
        logger.info("FactVerifier initialized")
    
    def verify(self, claim: str) -> VerificationResult:
        """
        验证单个声明
        
        Args:
            claim: 要验证的声明文本
            
        Returns:
            验证结果
        """
        # 提取声明类型
        claim_type = self._classify_claim(claim)
        
        # 根据类型选择验证方法
        if claim_type == "statistic":
            return self._verify_statistic(claim)
        elif claim_type == "date":
            return self._verify_date(claim)
        elif claim_type == "amount":
            return self._verify_amount(claim)
        elif claim_type == "metric":
            return self._verify_metric(claim)
        else:
            return self._verify_general(claim)
    
    def verify_batch(self, claims: List[str]) -> List[VerificationResult]:
        """
        批量验证声明
        
        Args:
            claims: 声明列表
            
        Returns:
            验证结果列表
        """
        return [self.verify(claim) for claim in claims]
    
    def _classify_claim(self, claim: str) -> str:
        """
        分类声明类型
        
        Returns:
            声明类型：statistic/date/amount/metric/general
        """
        # 统计数据模式
        if re.search(r'\d+\s*(%|百分比|倍|个|人|次)', claim):
            return "statistic"
        
        # 日期模式
        if re.search(r'\d{4}年|\d{1,2}月\d{1,2}日', claim):
            return "date"
        
        # 金额模式
        if re.search(r'[\d\.]+\s*(亿|万|千|百|十)?\s*(元|美元|人民币)', claim):
            return "amount"
        
        # 度量模式
        if re.search(r'[\d\.]+\s*(公里|米|千米|cm|mm|m|kg|g|吨)', claim):
            return "metric"
        
        return "general"
    
    def _verify_statistic(self, claim: str) -> VerificationResult:
        """
        验证统计数据声明
        
        注意：这是一个基础实现，实际应用中可以接入搜索引擎或数据库
        """
        # 提取数字
        numbers = re.findall(r'\d+\.?\d*', claim)
        
        # 基础验证：检查数字合理性
        if not numbers:
            return VerificationResult(
                is_verified=False,
                confidence=0.0,
                sources=[],
                note="无法提取统计数字"
            )
        
        # 标记为需要外部验证
        return VerificationResult(
            is_verified=False,
            confidence=0.5,
            sources=[],
            note="统计数据需要外部验证"
        )
    
    def _verify_date(self, claim: str) -> VerificationResult:
        """验证日期声明"""
        # 提取年份
        year_match = re.search(r'(\d{4})年', claim)
        
        if year_match:
            year = int(year_match.group(1))
            current_year = 2026  # 可以根据实际情况更新
            
            # 基本合理性检查
            if 1900 <= year <= current_year + 1:
                return VerificationResult(
                    is_verified=True,
                    confidence=0.8,
                    sources=[],
                    note=f"年份 {year} 在合理范围内"
                )
            else:
                return VerificationResult(
                    is_verified=False,
                    confidence=0.3,
                    sources=[],
                    note=f"年份 {year} 超出合理范围"
                )
        
        return VerificationResult(
            is_verified=False,
            confidence=0.5,
            sources=[],
            note="日期格式无法验证"
        )
    
    def _verify_amount(self, claim: str) -> VerificationResult:
        """验证金额声明"""
        # 提取金额数字
        amount_match = re.search(r'([\d\.]+)\s*(亿|万|千|百|十)?', claim)
        
        if amount_match:
            amount = float(amount_match.group(1))
            unit = amount_match.group(2) or ""
            
            # 基础合理性检查（极度简化的示例）
            if amount > 0:
                return VerificationResult(
                    is_verified=True,
                    confidence=0.6,
                    sources=[],
                    note=f"金额格式正确"
                )
        
        return VerificationResult(
            is_verified=False,
            confidence=0.4,
            sources=[],
            note="金额格式异常"
        )
    
    def _verify_metric(self, claim: str) -> VerificationResult:
        """验证度量声明"""
        # 提取数字和单位
        metric_match = re.search(r'([\d\.]+)\s*(公里|米|千米|cm|mm|m|kg|g|吨)', claim)
        
        if metric_match:
            value = float(metric_match.group(1))
            unit = metric_match.group(2)
            
            # 基础合理性
            if value >= 0:
                return VerificationResult(
                    is_verified=True,
                    confidence=0.7,
                    sources=[],
                    note=f"度量值格式正确"
                )
        
        return VerificationResult(
            is_verified=False,
            confidence=0.4,
            sources=[],
            note="度量格式异常"
        )
    
    def _verify_general(self, claim: str) -> VerificationResult:
        """通用验证"""
        # 通用声明标记为需要验证
        return VerificationResult(
            is_verified=False,
            confidence=0.5,
            sources=[],
            note="通用声明需要外部验证"
        )
    
    def extract_claims(self, text: str) -> List[str]:
        """
        从文本中提取潜在的声明
        
        Args:
            text: 输入文本
            
        Returns:
            声明列表
        """
        claims = []
        
        # 提取带数字的句子
        sentences = re.split(r'[。！？\n]', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # 包含数字的可能声明
            if re.search(r'\d', sentence):
                claims.append(sentence)
            
            # 包含特定关键词的声明
            elif any(kw in sentence for kw in ["根据", "表明", "显示", "指出"]):
                claims.append(sentence)
        
        return claims
