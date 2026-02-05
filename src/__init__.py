"""
Hallucination Guard - 防幻觉系统

核心模块入口
"""

from .detector import HallucinationDetector
from .confidence_scorer import ConfidenceScorer
from .monitor import HallucinationMonitor
from .alert_manager import AlertManager
from .intervention import InterventionHandler

__version__ = "1.0.0"
__all__ = [
    "HallucinationDetector",
    "ConfidenceScorer", 
    "HallucinationMonitor",
    "AlertManager",
    "InterventionHandler"
]
