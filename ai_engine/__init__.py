
# ==========================================
# EDUSWAP - AI ENGINE PACKAGE
# ==========================================

from .config import (
    PROJECT_NAME,
    MAX_RECOMMENDATIONS,
    MIN_MATCH_SCORE,
    MATCH_WEIGHTS
)

from .embeddings import EmbeddingEngine

from .semantic_matcher import SemanticMatcher

from .vector_search import VectorSearch

from .recommendations import RecommendationEngine

from .explanation_engine import ExplanationEngine

from .feedback_engine import FeedbackEngine

from .analytics_engine import AnalyticsEngine


__version__ = "1.0.0"


__all__ = [

    "PROJECT_NAME",

    "MAX_RECOMMENDATIONS",

    "MIN_MATCH_SCORE",

    "MATCH_WEIGHTS",

    "EmbeddingEngine",

    "SemanticMatcher",

    "VectorSearch",

    "RecommendationEngine",

    "ExplanationEngine",

    "FeedbackEngine",

    "AnalyticsEngine"

]
