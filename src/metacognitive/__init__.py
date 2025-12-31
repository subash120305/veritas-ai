"""Meta-cognitive module for self-monitoring and correction."""

from .uncertainty import UncertaintyEstimator
from .classifier import ErrorClassifier, ErrorType, ErrorClassification
from .correction import SelfCorrectionEngine, CorrectionResult

__all__ = [
    "UncertaintyEstimator",
    "ErrorClassifier", 
    "ErrorType",
    "ErrorClassification",
    "SelfCorrectionEngine",
    "CorrectionResult"
]
