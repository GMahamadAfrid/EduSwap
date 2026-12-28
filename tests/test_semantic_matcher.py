
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_engine import SemanticMatcher


def test_semantic_matcher():
    matcher = SemanticMatcher()

    result = matcher.match_skills(
        ["Python Programming", "Web Development"],
        ["Python", "Website Design"]
    )

    assert result is not None
    assert "score" in result
    assert 0 <= result["score"] <= 100
    assert result["total_required"] == 2
    assert result["total_matched"] >= 1

    print("Semantic Matcher Test: PASSED")
    print(result)
