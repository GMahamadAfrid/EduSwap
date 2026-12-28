
# ==========================================
# EDUSWAP - SEMANTIC EMBEDDING ENGINE
# ==========================================

import numpy as np
from sentence_transformers import SentenceTransformer

from .config import (
    MODEL_NAME,
    EMBEDDING_BATCH_SIZE,
    NORMALIZE_EMBEDDINGS
)


class EmbeddingEngine:

    def __init__(self):

        self.model = SentenceTransformer(MODEL_NAME)

    # Generate embedding for one text
    def generate_embedding(self, text):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Input text cannot be empty.")

        embedding = self.model.encode(
            text.strip(),
            normalize_embeddings=NORMALIZE_EMBEDDINGS
        )

        return np.asarray(embedding, dtype=np.float32)

    # Generate embeddings for multiple texts
    def generate_embeddings(self, texts):

        if not texts:
            return np.empty((0, 0), dtype=np.float32)

        cleaned_texts = []

        for text in texts:

            if not isinstance(text, str) or not text.strip():
                raise ValueError("All input texts must be non-empty.")

            cleaned_texts.append(text.strip())

        embeddings = self.model.encode(
            cleaned_texts,
            batch_size=EMBEDDING_BATCH_SIZE,
            show_progress_bar=False,
            normalize_embeddings=NORMALIZE_EMBEDDINGS
        )

        return np.asarray(embeddings, dtype=np.float32)

    # Calculate cosine similarity
    def calculate_similarity(self, embedding1, embedding2):

        embedding1 = np.asarray(embedding1, dtype=np.float32)
        embedding2 = np.asarray(embedding2, dtype=np.float32)

        if embedding1.shape != embedding2.shape:
            raise ValueError("Embedding dimensions must match.")

        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = np.dot(
            embedding1,
            embedding2
        ) / (norm1 * norm2)

        return float(np.clip(similarity, -1.0, 1.0))

    # Compare two skill descriptions
    def compare_skills(self, skill1, skill2):

        embedding1 = self.generate_embedding(skill1)
        embedding2 = self.generate_embedding(skill2)

        similarity = self.calculate_similarity(
            embedding1,
            embedding2
        )

        return {
            "skill_1": skill1,
            "skill_2": skill2,
            "similarity": round(similarity, 4),
            "similarity_percentage": round(
                max(0.0, similarity) * 100, 2
            )
        }

    # Find the most similar skill
    def find_similar_skills(self, target_skill, available_skills):

        if not available_skills:
            return []

        target_embedding = self.generate_embedding(target_skill)

        skill_embeddings = self.generate_embeddings(
            available_skills
        )

        similarities = np.dot(
            skill_embeddings,
            target_embedding
        )

        results = []

        for index, skill in enumerate(available_skills):

            results.append({
                "skill": skill,
                "similarity": round(
                    float(similarities[index]), 4
                )
            })

        results.sort(
            key=lambda item: item["similarity"],
            reverse=True
        )

        return results
