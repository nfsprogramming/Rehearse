class FeedbackService:
    def generate_feedback(self, scores: dict):
        """
        Generates natural language feedback based on scores.
        TODO: Integrate GPT API for more dynamic feedback.
        """
        confidence = scores.get("confidence", 0)
        if confidence > 80:
            return "You demonstrated excellent confidence!"
        elif confidence > 50:
            return "Your confidence is okay, but try maintaining more eye contact."
        else:
            return "You seem nervous. Practice speaking slowly and breathing."
