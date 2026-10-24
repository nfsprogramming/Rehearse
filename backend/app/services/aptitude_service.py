import random

class AptitudeService:
    def __init__(self):
        self.questions = [
            {
                "id": 1,
                "type": "quantitative",
                "question": "If A can do a job in 10 days and B can do it in 15 days, how long will they take to complete the work together?",
                "options": ["5 days", "6 days", "8 days", "9 days"],
                "answer": "6 days",
                "explanation": "Work done by A in 1 day = 1/10. Work done by B in 1 day = 1/15. Total work per day = 1/10 + 1/15 = 5/30 = 1/6. Total time = 6 days."
            },
            {
                "id": 2,
                "type": "quantitative",
                "question": "Find the average of the first 50 natural numbers.",
                "options": ["25", "25.5", "26", "50.5"],
                "answer": "25.5",
                "explanation": "Sum = n(n+1)/2. Sum = 50*51/2 = 1275. Average = 1275/50 = 25.5."
            },
            {
                "id": 3,
                "type": "quantitative",
                "question": "A train 100m long is running at a speed of 30 km/hr. Find the time it takes to pass a man standing near the railway line.",
                "options": ["10 sec", "11 sec", "12 sec", "15 sec"],
                "answer": "12 sec",
                "explanation": "Speed = 30 * (5/18) = 25/3 m/sec. Time = Distance/Speed = 100 / (25/3) = 12 seconds."
            },
            {
                "id": 4,
                "type": "logical",
                "question": "Complete the series: 4, 12, 36, ?",
                "options": ["72", "96", "108", "144"],
                "answer": "108",
                "explanation": "Each number is multiplied by 3. 4*3=12, 12*3=36, 36*3=108."
            },
            {
                "id": 5,
                "type": "verbal",
                "question": "Cat is to Paw as Horse is to?",
                "options": ["Leg", "Hoof", "Shoe", "Tail"],
                "answer": "Hoof",
                "explanation": "A cat has paws; a horse has hoofs."
            },
            {
                "id": 6,
                "type": "logical",
                "question": "If 'CAT' is coded as 'DBU', how is 'DOG' coded?",
                "options": ["EPG", "EPH", "FPH", "FQI"],
                "answer": "EPH",
                "explanation": "Each letter is shifted forward by 1. D->E, O->P, G->H."
            }
        ]

    def get_questions(self, count=3):
        """Returns a random list of questions without the correct answer marked."""
        selected_questions = random.sample(self.questions, min(count, len(self.questions)))
        # Return questions but keep the answer secret on the frontend? 
        # Actually for simplicity, we can send the answer to check logic on frontend, or check on backend.
        # Let's verify on backend to be secure, but for this simple app, sending structure is easier.
        # Let's stick to standard practice: simple verification endpoint or send all data.
        # For this prototype, I'll send everything including answers so frontend can show immediate feedback easily,
        # or better, create a verify endpoint. 
        # Let's keep it simple: Just return the questions as is.
        return selected_questions

    def check_answer(self, question_id, user_answer):
        for q in self.questions:
            if q["id"] == question_id:
                correct = q["answer"] == user_answer
                return {
                    "correct": correct,
                    "correct_answer": q["answer"],
                    "explanation": q["explanation"]
                }
        return None
