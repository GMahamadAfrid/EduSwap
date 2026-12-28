
# ==========================================
# EDUSWAP - VECTOR SEARCH ENGINE
# ==========================================

import numpy as np

from .embeddings import EmbeddingEngine


class VectorSearch:

    def __init__(self):

        self.embedding_engine = EmbeddingEngine()

        self.student_vectors = []
        self.student_records = []

    # Build vector index for student teaching skills
    def build_index(self, students):

        self.student_vectors = []
        self.student_records = []

        if students is None or len(students) == 0:
            return 0

        for student in students:

            if hasattr(student, "to_dict"):
                student = student.to_dict()

            if not isinstance(student, dict):
                continue

            skills = student.get("teach_skills", [])

            if isinstance(skills, str):
                skills = skills.split(",")

            if not isinstance(skills, (list, tuple, set)):
                continue

            skills = [
                str(skill).strip()
                for skill in skills
                if skill and str(skill).strip()
            ]

            if not skills:
                continue

            skill_text = " ".join(skills)

            vector = self.embedding_engine.generate_embedding(
                skill_text
            )

            self.student_vectors.append(vector)

            self.student_records.append({
                "student_id": student.get("student_id"),
                "name": student.get("name", "Unknown"),
                "teach_skills": skills,
                "availability": student.get("availability", "")
            })

        return len(self.student_records)

    # Search students using a learning requirement
    def search(self, query, limit=10):

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not self.student_vectors:
            return []

        query_vector = self.embedding_engine.generate_embedding(
            query
        )

        vectors = np.vstack(self.student_vectors)

        similarities = np.dot(
            vectors,
            query_vector
        )

        results = []

        for index, score in enumerate(similarities):

            results.append({

                "student_id": self.student_records[index]["student_id"],

                "name": self.student_records[index]["name"],

                "teach_skills": self.student_records[index]["teach_skills"],

                "availability": self.student_records[index]["availability"],

                "similarity_score": round(
                    float(score), 4
                ),

                "similarity_percentage": round(
                    max(0.0, float(score)) * 100, 2
                )

            })

        results.sort(
            key=lambda item: item["similarity_score"],
            reverse=True
        )

        return results[:max(0, limit)]

    # Search using multiple learning skills
    def search_by_skills(self, skills, limit=10):

        if not skills:
            return []

        if isinstance(skills, str):
            skills = [skills]

        query = " ".join(
            str(skill).strip()
            for skill in skills
            if skill and str(skill).strip()
        )

        if not query:
            return []

        return self.search(query, limit)

    # Clear the vector index
    def clear_index(self):

        self.student_vectors = []
        self.student_records = []

    # Get indexed student count
    def get_index_size(self):

        return len(self.student_records)
