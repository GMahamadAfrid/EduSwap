
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_engine import (
    EmbeddingEngine,
    SemanticMatcher,
    RecommendationEngine,
    ExplanationEngine,
    FeedbackEngine,
    AnalyticsEngine
)


def test_ai_engine_imports():
    assert EmbeddingEngine is not None
    assert SemanticMatcher is not None
    assert RecommendationEngine is not None
    assert ExplanationEngine is not None
    assert FeedbackEngine is not None
    assert AnalyticsEngine is not None

    print("AI Engine Import Test: PASSED")
