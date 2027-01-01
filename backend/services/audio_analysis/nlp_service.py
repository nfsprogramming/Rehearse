from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import re

class NLPService:
    def __init__(self):
        self.analyzer = SentimentIntensityAnalyzer()
        
        self.power_words = [
            "achieved", "managed", "led", "developed", "created", "improved", 
            "increased", "decreased", "resolved", "negotiated", "won", "launched",
            "orchestrated", "spearheaded", "innovated", "implemented", "optimized",
            "transformed", "accelerated", "maximized"
        ]
        
        self.weak_words = [
            "maybe", "kinda", "sort of", "i think", "just", "basically", "actually",
            "stuff", "things", "probably", "umm", "like", "you know", "i guess",
            "kind of", "somewhat", "honestly"
        ]
        
        self.star_keywords = {
            "situation": ["when", "once", "situation", "background", "context"],
            "task": ["task", "goal", "challenge", "objective", "needed to"],
            "action": ["i did", "created", "used", "decided", "started", "analyzed"],
            "result": ["result", "outcome", "finally", "achieved", "ended up", "increased", "decreased"]
        }
        
        self.tech_keywords = {
            "software_engineer": ["code", "python", "java", "api", "database", "cloud", "aws", "algorithm", "system", "bug", "scale", "performance", "deployment", "git"],
            "data_scientist": ["model", "learning", "data", "accuracy", "feature", "regression", "classification", "cluster", "neural", "pandas", "insight", "analysis"],
            "ai_ml": ["tensor", "network", "gradient", "transformer", "bias", "variance", "epoch", "training", "inference", "gpu", "token", "embedding"],
            
            "accounting": ["ledger", "audit", "tax", "balance", "statement", "reconciliation", "compliance", "gaap", "ifrs", "budget", "variance"],
            "sales": ["pipeline", "lead", "close", "quota", "crm", "prospect", "negotiation", "contract", "revenue", "client", "objection"],
            "banking": ["equity", "debt", "risk", "portfolio", "yield", "derivative", "valuation", "capital", "regulation", "market", "asset"],
            "product_manager": ["roadmap", "stakeholder", "user", "metric", "kpi", "launch", "priority", "agile", "scrum", "vision", "strategy", "customer"],
            
            "amazon": ["customer", "ownership", "bias", "deliver", "standards", "invent", "simplify", "learn", "curious", "earns", "trust"],
            "google": ["scale", "impact", "user", "data", "innovation", "team", "inclusive", "feedback", "growth", "complex"],
            
            "hr": ["communication", "conflict", "team", "policy", "hiring", "culture", "empathy", "performance", "training", "development"]
        }

    def analyze_text(self, text: str, role: str = "general"):
        if not text:
             return {"error": "No text provided"}

        text_lower = text.lower()
        
        # 1. Sentiment Analysis
        vs = self.analyzer.polarity_scores(text)
        sentiment_score = vs['compound']
        
        sentiment_label = "Neutral"
        if sentiment_score >= 0.15: sentiment_label = "Positive & Enthusiastic"
        elif sentiment_score <= -0.10: sentiment_label = "Negative or Unsure"

        # 2. Key Phrase Detection (Power vs Weak)
        has = lambda w: re.search(rf"\b{re.escape(w)}\b", text_lower) is not None
        found_power_words = [word for word in self.power_words if has(word)]
        found_weak_words = [word for word in self.weak_words if has(word)]
        
        # 3. Technical Correctness (Role Based)
        # Defaults to 'hr' keywords if role is general or unknown, or combine basics
        keywords = self.tech_keywords.get(role, self.tech_keywords["hr"]) 
        found_tech_words = [k for k in keywords if has(k)]
        tech_score = min(100, (len(found_tech_words) * 10))

        # 4. STAR Method Scoring
        # Check if the answer hits the 4 pillars roughly
        star_hits = {"situation": 0, "task": 0, "action": 0, "result": 0}
        for section, kw_list in self.star_keywords.items():
            for kw in kw_list:
                if has(kw):
                    star_hits[section] += 1
        
        star_coverage = sum(1 for v in star_hits.values() if v > 0)
        star_score = (star_coverage / 4) * 100
        
        # 5. Clarity & Tone
        blob = TextBlob(text)
        sentences = blob.sentences
        avg_sentence_len = sum(len(s.words) for s in sentences) / len(sentences) if sentences else 0
        
        clarity_score = 100
        if avg_sentence_len > 30: clarity_score -= 15 # Run-on sentences
        if avg_sentence_len < 4: clarity_score -= 10 # Fragmented
        
        # 6. Overall Application/Answer Score
        # Base 60 + adjustments
        grammar_score = 70 
        grammar_score += (len(found_power_words) * 3)
        grammar_score -= (len(found_weak_words) * 4)
        grammar_score += (star_score * 0.2)
        grammar_score += (tech_score * 0.1)
        
        final_score = max(0, min(100, grammar_score))

        # Feedback Generation
        feedback = []
        
        # Content Feedback
        if star_score < 50:
            feedback.append("Try structuring your answer with the STAR method (Situation, Task, Action, Result).")
        elif star_score == 100:
            feedback.append("Excellent structured answer (STAR met).")
            
        # Tone Feedback
        if len(found_weak_words) > 0:
            feedback.append(f"Cut filler words like '{found_weak_words[0]}'.")
        else:
            feedback.append("Your speech was concise and professional.")
            
        if len(found_tech_words) < 2 and role != 'hr':
            feedback.append(f"Show more technical depth. Mention specific tools/methods for {role.replace('_',' ')}.")
        
        if sentiment_score < 0:
            feedback.append("Keep the tone positive, even when discussing challenges.")

        return {
            "grammar_score": round(final_score, 1),
            "clarity_score": round(clarity_score, 1),
            "star_score": star_score,
            "technical_score": tech_score,
            "sentiment": sentiment_label,
            "word_count": len(text.split()),
            "found_power_words": found_power_words,
            "found_fillers": found_weak_words,
            "found_tech_keywords": found_tech_words,
            "feedback": " ".join(feedback)
        }
