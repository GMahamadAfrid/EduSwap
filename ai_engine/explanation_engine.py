
# ==========================================
# EDUSWAP - EXPLAINABLE AI ENGINE
# ==========================================

class ExplanationEngine:

    def __init__(self):
        self.project_name = "EduSwap"

    # Generate explanation for a recommendation
    def explain_recommendation(self, recommendation):

        name = recommendation.get("name", "Student")

        score = recommendation.get(
            "compatibility_score", 0
        )

        primary_score = recommendation.get(
            "primary_skill_score", 0
        )

        reverse_score = recommendation.get(
            "reverse_skill_score", 0
        )

        availability = recommendation.get(
            "availability_score", 0
        )

        preference = recommendation.get(
            "preference_score", 0
        )

        semantic = recommendation.get(
            "semantic_score", 0
        )

        matched = recommendation.get(
            "matched_skills", []
        )

        unmatched = recommendation.get(
            "unmatched_skills", []
        )

        reverse = recommendation.get(
            "reverse_matches", []
        )

        # Identify matched skill names
        matched_names = [
            item.get("required_skill", "")
            for item in matched
        ]

        reverse_names = [
            item.get("required_skill", "")
            for item in reverse
        ]

        reasons = []

        if matched_names:

            reasons.append(
                "The student can teach skills you want to learn: "
                + ", ".join(matched_names)
            )

        if reverse_names:

            reasons.append(
                "You can also teach skills the student wants to learn: "
                + ", ".join(reverse_names)
            )

        if availability >= 75:

            reasons.append(
                "Your availability is compatible."
            )

        if preference >= 75:

            reasons.append(
                "Your preferred learning modes are compatible."
            )

        if semantic >= 60:

            reasons.append(
                "The AI identified strong semantic relevance "
                "between the skill descriptions."
            )

        if unmatched:

            reasons.append(
                "Some requested skills are not matched: "
                + ", ".join(unmatched)
            )

        if not reasons:

            reasons.append(
                "The recommendation is based on the calculated "
                "compatibility score."
            )

        # Score interpretation
        if score >= 80:

            rating = "Excellent Match"

        elif score >= 65:

            rating = "Very Good Match"

        elif score >= 50:

            rating = "Good Match"

        else:

            rating = "Potential Match"

        return {

            "student_name": name,

            "compatibility_score": round(score, 2),

            "match_category": rating,

            "primary_skill_score": primary_score,

            "reverse_skill_score": reverse_score,

            "availability_score": availability,

            "preference_score": preference,

            "semantic_score": semantic,

            "matched_skills": matched_names,

            "reverse_matched_skills": reverse_names,

            "unmatched_skills": unmatched,

            "reasons": reasons,

            "summary": (
                f"{name} is recommended with a "
                f"{score:.2f}% compatibility score. "
                f"Category: {rating}."
            )

        }

    # Generate explanations for multiple recommendations
    def explain_all(self, recommendations):

        explanations = []

        for recommendation in recommendations:

            explanations.append(
                self.explain_recommendation(recommendation)
            )

        return explanations

    # Generate readable text
    def generate_text(self, recommendation):

        explanation = self.explain_recommendation(
            recommendation
        )

        text = []

        text.append(
            f"Student: {explanation['student_name']}"
        )

        text.append(
            f"Compatibility: "
            f"{explanation['compatibility_score']}%"
        )

        text.append(
            f"Match Category: {explanation['match_category']}"
        )

        text.append("Reasons:")

        for reason in explanation["reasons"]:

            text.append("- " + reason)

        return "\n".join(text)
