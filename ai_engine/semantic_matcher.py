
# ==========================================
# EDUSWAP - SEMANTIC SKILL MATCHER
# ==========================================

from .embeddings import EmbeddingEngine
from .config import SEMANTIC_SIMILARITY_THRESHOLD


class SemanticMatcher:

    def __init__(self):

        self.embedding_engine = EmbeddingEngine()

        self.threshold = SEMANTIC_SIMILARITY_THRESHOLD

    # Match learning skills with teaching skills
    def match_skills(self, required_skills, available_skills):

        if not required_skills or not available_skills:

            return {
                "score": 0.0,
                "matched_skills": [],
                "unmatched_skills": [],
                "total_required": len(required_skills or []),
                "total_matched": 0
            }

        required_skills = list(dict.fromkeys(
            str(skill).strip()
            for skill in required_skills
            if skill and str(skill).strip()
        ))

        available_skills = list(dict.fromkeys(
            str(skill).strip()
            for skill in available_skills
            if skill and str(skill).strip()
        ))

        if not required_skills or not available_skills:

            return {
                "score": 0.0,
                "matched_skills": [],
                "unmatched_skills": required_skills,
                "total_required": len(required_skills),
                "total_matched": 0
            }

        required_embeddings = (
            self.embedding_engine.generate_embeddings(
                required_skills
            )
        )

        available_embeddings = (
            self.embedding_engine.generate_embeddings(
                available_skills
            )
        )

        import numpy as np

        similarity_matrix = np.dot(
            required_embeddings,
            available_embeddings.T
        )

        matched_skills = []
        unmatched_skills = []

        total_similarity = 0.0

        for index, required_skill in enumerate(required_skills):

            similarities = similarity_matrix[index]

            best_index = int(np.argmax(similarities))

            best_similarity = float(
                similarities[best_index]
            )

            best_available = available_skills[best_index]

            if (
                required_skill.lower() == best_available.lower()
                or best_similarity >= self.threshold
            ):

                matched_skills.append({

                    "required_skill": required_skill,

                    "matched_skill": best_available,

                    "similarity": round(
                        best_similarity, 4
                    ),

                    "similarity_percentage": round(
                        max(0.0, best_similarity) * 100, 2
                    )

                })

                total_similarity += max(
                    0.0, best_similarity
                )

            else:

                unmatched_skills.append(required_skill)

        if required_skills:

            final_score = (
                total_similarity / len(required_skills)
            ) * 100

        else:

            final_score = 0.0

        return {

            "score": round(final_score, 2),

            "matched_skills": matched_skills,

            "unmatched_skills": unmatched_skills,

            "total_required": len(required_skills),

            "total_matched": len(matched_skills)

        }

    # Find related skills for a given skill
    def find_related_skills(
        self,
        target_skill,
        available_skills,
        limit=5
    ):

        results = self.embedding_engine.find_similar_skills(
            target_skill,
            available_skills
        )

        return [
            result
            for result in results
            if (
                result["skill"].lower() == target_skill.lower()
                or result["similarity"] >= self.threshold
            )
        ][:limit]

    # Compare two skill lists
    def compare_skill_lists(
        self,
        learning_skills,
        teaching_skills
    ):

        return self.match_skills(
            learning_skills,
            teaching_skills
        )
