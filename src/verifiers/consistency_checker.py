"""
一致性检查器
检查上下文一致性
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from collections import Counter

logger = logging.getLogger(__name__)


@dataclass
class ConsistencyResult:
    """一致性检查结果"""
    is_consistent: bool
    consistency_score: float
    conflicts: List[Dict[str, Any]]
    details: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_consistent": self.is_consistent,
            "consistency_score": self.consistency_score,
            "conflicts": self.conflicts,
            "details": self.details,
        }


class ConsistencyChecker:
    """
    一致性检查器
    检查文本与上下文的一致性
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化检查器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        self.history_window = self.config.get("history_window", 10)
        self.similarity_threshold = self.config.get("similarity_threshold", 0.5)
        
        logger.info("ConsistencyChecker initialized")
    
    def check(
        self, 
        current_text: str, 
        history: List[str],
        current_facts: Optional[Dict[str, Any]] = None
    ) -> ConsistencyResult:
        """
        检查一致性
        
        Args:
            current_text: 当前文本
            history: 历史文本列表
            current_facts: 当前提取的事实
            
        Returns:
            一致性检查结果
        """
        if not history:
            return ConsistencyResult(
                is_consistent=True,
                consistency_score=1.0,
                conflicts=[],
                details={"message": "No history to compare"}
            )
        
        conflicts = []
        
        # 1. 主题一致性检查
        topic_result = self._check_topic_consistency(current_text, history)
        if topic_result["score"] < self.similarity_threshold:
            conflicts.append({
                "type": "topic_deviation",
                "message": "主题偏离历史上下文",
                "score": topic_result["score"]
            })
        
        # 2. 实体一致性检查
        entity_result = self._check_entity_consistency(current_text, history)
        conflicts.extend(entity_result["conflicts"])
        
        # 3. 数值一致性检查
        numeric_result = self._check_numeric_consistency(current_text, history)
        conflicts.extend(numeric_result["conflicts"])
        
        # 4. 时态一致性检查
        tense_result = self._check_tense_consistency(current_text, history)
        if not tense_result["consistent"]:
            conflicts.append({
                "type": "tense_inconsistency",
                "message": "时态使用不一致"
            })
        
        # 计算综合一致性分数
        consistency_score = self._calculate_overall_consistency(
            topic_result, entity_result, numeric_result, tense_result
        )
        
        is_consistent = consistency_score >= self.similarity_threshold and len(conflicts) == 0
        
        return ConsistencyResult(
            is_consistent=is_consistent,
            consistency_score=round(consistency_score, 3),
            conflicts=conflicts,
            details={
                "topic_score": topic_result["score"],
                "entity_conflicts": len(entity_result["conflicts"]),
                "numeric_conflicts": len(numeric_result["conflicts"]),
                "history_length": len(history)
            }
        )
    
    def check_self_consistency(self, text: str) -> ConsistencyResult:
        """
        检查文本内部一致性
        
        Args:
            text: 要检查的文本
            
        Returns:
            一致性检查结果
        """
        conflicts = []
        
        # 1. 检查自我矛盾
        sentences = re.split(r'[。！？\n]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # 提取每句中的关键数值声明
        facts_by_sentence = []
        for i, sent in enumerate(sentences):
            numbers = re.findall(r'\d+\.?\d*', sent)
            if numbers:
                facts_by_sentence.append({"index": i, "sentence": sent, "numbers": numbers})
        
        # 检查数值矛盾
        for i, fact1 in enumerate(facts_by_sentence):
            for fact2 in facts_by_sentence[i+1:]:
                if fact1["numbers"] == fact2["numbers"]:
                    # 相同数值，检查上下文是否矛盾
                    if self._is_contradictory_context(fact1["sentence"], fact2["sentence"]):
                        conflicts.append({
                            "type": "self_contradiction",
                            "message": f"句子{fact1['index']+1}和句子{fact2['index']+1}存在矛盾",
                            "sentence1": fact1["sentence"],
                            "sentence2": fact2["sentence"]
                        })
        
        # 2. 检查时态一致性
        past_tense = len(re.findall(r'曾经|过去|以前|已|了', text))
        present_tense = len(re.findall(r'现在|目前|当前|正在', text))
        future_tense = len(re.findall(r'将来|未来|将要|会', text))
        
        tenses = [(past_tense, "past"), (present_tense, "present"), (future_tense, "future")]
        dominant_tense = max(tenses, key=lambda x: x[0])
        
        tense_consistency = 1.0
        if dominant_tense[0] > 0:
            other_tenses = [t[0] for t in tenses if t[1] != dominant_tense[1]]
            if max(other_tenses) > dominant_tense[0] * 0.3:
                tense_consistency = 0.7
                conflicts.append({
                    "type": "mixed_tenses",
                    "message": "文本中混合使用不同时态"
                })
        
        consistency_score = 1.0 - (len(conflicts) * 0.2)
        consistency_score = max(0.0, min(1.0, consistency_score))
        
        return ConsistencyResult(
            is_consistent=len(conflicts) == 0,
            consistency_score=round(consistency_score, 3),
            conflicts=conflicts,
            details={
                "sentence_count": len(sentences),
                "tense_analysis": {
                    "past": past_tense,
                    "present": present_tense,
                    "future": future_tense
                }
            }
        )
    
    def _check_topic_consistency(self, current: str, history: List[str]) -> Dict[str, Any]:
        """检查主题一致性"""
        # 提取关键词
        current_keywords = set(self._extract_keywords(current))
        
        if not current_keywords:
            return {"score": 0.5, "keywords": []}
        
        # 合并历史文本
        history_text = " ".join(history[-self.history_window:])
        history_keywords = set(self._extract_keywords(history_text))
        
        if not history_keywords:
            return {"score": 0.7, "keywords": list(current_keywords)}
        
        # 计算Jaccard相似度
        intersection = current_keywords & history_keywords
        union = current_keywords | history_keywords
        
        similarity = len(intersection) / len(union) if union else 0
        
        return {
            "score": round(similarity, 3),
            "keywords": list(intersection),
            "current_keywords_count": len(current_keywords),
            "history_keywords_count": len(history_keywords)
        }
    
    def _check_entity_consistency(self, current: str, history: List[str]) -> Dict[str, Any]:
        """检查实体一致性"""
        conflicts = []
        
        # 提取当前文本的实体
        current_entities = self._extract_entities(current)
        
        # 提取历史文本的实体
        history_text = " ".join(history[-self.history_window:])
        history_entities = self._extract_entities(history_text)
        
        # 检查实体冲突
        # 例如：同一实体在不同文本中有矛盾描述
        for entity in current_entities["people"]:
            if entity in history_entities["people"]:
                # 检查描述是否矛盾
                current_desc = self._get_entity_description(current, entity)
                history_desc = self._get_entity_description(history_text, entity)
                
                if current_desc and history_desc:
                    contradiction = self._detect_description_contradiction(
                        current_desc, history_desc
                    )
                    if contradiction:
                        conflicts.append({
                            "type": "entity_contradiction",
                            "entity": entity,
                            "message": f"实体'{entity}'的描述存在矛盾"
                        })
        
        return {"conflicts": conflicts, "entities_checked": len(current_entities["people"])}
    
    def _check_numeric_consistency(self, current: str, history: List[str]) -> Dict[str, Any]:
        """检查数值一致性"""
        conflicts = []
        
        # 提取数值声明
        current_numbers = re.findall(r'\d+\.?\d*\s*[亿元万人%]', current)
        
        for num in current_numbers:
            number_value = re.findall(r'\d+\.?\d*', num)[0]
            unit = re.findall(r'[亿元万人%]', num)[0] if re.findall(r'[亿元万人%]', num) else ""
            
            # 在历史中查找相同数值
            for hist in history[-5:]:  # 只检查最近5条
                hist_numbers = re.findall(r'\d+\.?\d*\s*[亿元万人%]', hist)
                for hist_num in hist_numbers:
                    hist_value = re.findall(r'\d+\.?\d*', hist_num)[0]
                    hist_unit = re.findall(r'[亿元万人%]', hist_num)[0] if re.findall(r'[亿元万人%]', hist_num) else ""
                    
                    # 数值相同但单位不同
                    if number_value == hist_value and unit != hist_unit:
                        conflicts.append({
                            "type": "numeric_unit_mismatch",
                            "message": f"数值{number_value}单位不一致: {unit} vs {hist_unit}"
                        })
        
        return {"conflicts": conflicts}
    
    def _check_tense_consistency(self, current: str, history: List[str]) -> Dict[str, Any]:
        """检查时态一致性"""
        # 简化的时态检测
        history_text = " ".join(history[-3:])
        
        current_past = bool(re.search(r'曾经|过去|以前|已|了', current))
        history_past = bool(re.search(r'曾经|过去|以前|已|了', history_text))
        
        current_future = bool(re.search(r'将来|未来|将要|会', current))
        history_future = bool(re.search(r'将来|未来|将要|会', history_text))
        
        # 检查是否时态突然切换
        consistent = not ((current_past and history_future) or (current_future and history_past))
        
        return {"consistent": consistent}
    
    def _extract_keywords(self, text: str, min_length: int = 2) -> List[str]:
        """提取关键词"""
        # 分词（简化版）
        words = re.findall(r'[\u4e00-\u9fa5]+|[a-zA-Z]+', text)
        
        # 过滤停用词和短词
        stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        
        keywords = []
        for word in words:
            if len(word) >= min_length and word not in stopwords:
                keywords.append(word.lower() if word.isalpha() else word)
        
        return keywords
    
    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """提取实体"""
        entities = {
            "people": [],
            "places": [],
            "organizations": [],
            "dates": []
        }
        
        # 人名（简化：大写字母开头的英文名字）
        entities["people"] = re.findall(r'[A-Z][a-z]+\s[A-Z][a-z]+', text)
        
        # 地名（包含"国"、"省"、"市"等的词）
        entities["places"] = re.findall(r'[\u4e00-\u9fa5]+(?:国|省|市|县|区|镇|村)', text)
        
        # 日期
        entities["dates"] = re.findall(r'\d{4}年|\d{1,2}月|\d{1,2}日', text)
        
        return entities
    
    def _get_entity_description(self, text: str, entity: str, window: int = 20) -> str:
        """获取实体周围的描述"""
        pattern = re.escape(entity)
        match = re.search(pattern, text)
        
        if match:
            start = max(0, match.start() - window)
            end = min(len(text), match.end() + window)
            return text[start:end]
        
        return ""
    
    def _detect_description_contradiction(self, desc1: str, desc2: str) -> bool:
        """检测描述是否矛盾"""
        # 简化的矛盾检测
        contradiction_pairs = [
            (r'男', r'女'),
            (r'成功', r'失败'),
            (r'支持', r'反对'),
            (r'增加', r'减少'),
            (r'上升', r'下降'),
            (r'好', r'坏'),
            (r'大', r'小'),
        ]
        
        for pos, neg in contradiction_pairs:
            if re.search(pos, desc1) and re.search(neg, desc2):
                return True
            if re.search(neg, desc1) and re.search(pos, desc2):
                return True
        
        return False
    
    def _is_contradictory_context(self, sent1: str, sent2: str) -> bool:
        """判断两个句子的上下文是否矛盾"""
        # 检查是否包含否定词
        negations = ['不', '没', '无', '非', '未']
        
        sent1_neg = any(n in sent1 for n in negations)
        sent2_neg = any(n in sent2 for n in negations)
        
        # 一个肯定一个否定，可能矛盾
        if sent1_neg != sent2_neg:
            # 进一步检查是否描述同一事物
            # 简化：检查是否有足够的关键词重叠
            words1 = set(self._extract_keywords(sent1))
            words2 = set(self._extract_keywords(sent2))
            
            if words1 and words2:
                overlap = len(words1 & words2) / max(len(words1), len(words2))
                if overlap > 0.5:
                    return True
        
        return False
    
    def _calculate_overall_consistency(self, *results) -> float:
        """计算综合一致性分数"""
        scores = []
        
        for result in results:
            if isinstance(result, dict) and "score" in result:
                scores.append(result["score"])
        
        if not scores:
            return 0.5
        
        return sum(scores) / len(scores)
