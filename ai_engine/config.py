
# ==========================================
# EDUSWAP - ADVANCED AI ENGINE CONFIGURATION
# ==========================================

PROJECT_NAME = "EduSwap"

# Semantic Embedding Model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Recommendation Settings
MAX_RECOMMENDATIONS = 10
MIN_MATCH_SCORE = 30.0

# AI Matching Weights (Total = 100%)
MATCH_WEIGHTS = {
    "primary_skill": 0.40,
    "reverse_skill": 0.25,
    "availability": 0.15,
    "preference": 0.10,
    "feedback": 0.10
}

# Similarity Settings
SEMANTIC_SIMILARITY_THRESHOLD = 0.45
SKILL_SIMILARITY_THRESHOLD = 0.40

# Embedding Settings
EMBEDDING_BATCH_SIZE = 32
NORMALIZE_EMBEDDINGS = True

# Recommendation Settings
ENABLE_BIDIRECTIONAL_MATCHING = True
ENABLE_PERSONALIZED_RECOMMENDATIONS = True
ENABLE_EXPLANATIONS = True

# Feedback Settings
ENABLE_FEEDBACK_LEARNING = True
MIN_FEEDBACK_COUNT = 3

# Analytics Settings
ENABLE_ANALYTICS = True
GENERATE_REPORTS = True

# Database Settings
DATABASE_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "database": "eduswap",
    "user": "root"
}
