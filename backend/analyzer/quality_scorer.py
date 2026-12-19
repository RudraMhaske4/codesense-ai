
class QualityScorer:

    def __init__(self, risks):
        self.risks = risks

    def calculate(self):

        production_risks = [
            risk for risk in self.risks
            if risk.get("code_type", "production") == "production"
        ]

        test_risks = [
            risk for risk in self.risks
            if risk.get("code_type") == "test"
        ]

        high_risks = sum(
            1 for risk in production_risks
            if risk["severity"] == "High"
        )

        medium_risks = sum(
            1 for risk in production_risks
            if risk["severity"] == "Medium"
        )

        test_high_risks = sum(
            1 for risk in test_risks
            if risk["severity"] == "High"
        )

        test_medium_risks = sum(
            1 for risk in test_risks
            if risk["severity"] == "Medium"
        )

        # Production quality score only.
        score = 100
        score -= high_risks * 15
        score -= medium_risks * 5
        score = max(0, min(100, score))

        if score >= 85:
            rating = "Good"
        elif score >= 60:
            rating = "Moderate"
        else:
            rating = "Needs Improvement"

        return {
            "quality_score": score,
            "rating": rating,

            # Production risk counts.
            "high_risks": high_risks,
            "medium_risks": medium_risks,
            "total_risks": len(production_risks),

            # Test risk counts, reported separately.
            "test_high_risks": test_high_risks,
            "test_medium_risks": test_medium_risks,
            "test_total_risks": len(test_risks)
        }
