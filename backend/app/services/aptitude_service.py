import json
import os
import random
from collections import Counter


class AptitudeService:
    def __init__(self):
        self.questions = self._load_questions()

    def _load_questions(self) -> list[dict]:
        bank_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "aptitude_bank.json")
        try:
            with open(bank_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and data:
                return data
        except Exception:
            pass
        return []

    def get_meta(self) -> dict:
        counts = dict(Counter(q.get("type", "general") for q in self.questions))
        return {
            "total": len(self.questions),
            "categories": counts,
        }

    def get_questions(self, count: int = 10, category: str = "all") -> list[dict]:
        """Returns randomized aptitude questions without leaking answers or explanations."""
        cat = (category or "all").strip().lower()
        pool = self.questions if cat == "all" else [q for q in self.questions if q.get("type") == cat]
        if not pool:
            return []

        n = max(1, min(count, len(pool)))
        if cat == "all" and n >= 4:
            # Stratified mix across available sections so every quiz feels balanced
            by_cat: dict[str, list[dict]] = {}
            for q in pool:
                by_cat.setdefault(q.get("type", "general"), []).append(q)
            for items in by_cat.values():
                random.shuffle(items)

            selected = []
            keys = list(by_cat.keys())
            while len(selected) < n:
                added_any = False
                for k in keys:
                    if by_cat[k] and len(selected) < n:
                        selected.append(by_cat[k].pop())
                        added_any = True
                if not added_any:
                    break
            random.shuffle(selected)
        else:
            selected = random.sample(pool, n)

        return [
            {k: q[k] for k in ("id", "type", "topic", "question", "options") if k in q}
            for q in selected
        ]

    def check_answer(self, question_id: int, user_answer: str):
        for q in self.questions:
            if q["id"] == question_id:
                correct = q["answer"] == user_answer
                return {
                    "correct": correct,
                    "correct_answer": q["answer"],
                    "explanation": q["explanation"],
                }
        return None
