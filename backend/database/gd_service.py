from ai_engine.gd_graph import gd_graph
from ai_engine.analyst import analyst_brain
from ai_engine.interviewer import interviewer_brain
from ai_engine.candidate import candidate_brain
import json

class GDService:
    def __init__(self):
        self.training_logs = []

    async def run_self_training_cycle(self, topic_id=None, turns=3):
        """
        AI-on-AI Self-Training Loop.
        Brain A (Interviewer) vs Brain C (Candidate), evaluated by Brain B (Analyst).
        """
        if not topic_id:
            import random
            topic_id = random.choice(list(analyst_brain.raw_knowledge.keys()))
            
        topic_title = analyst_brain.raw_knowledge.get(topic_id, {}).get("title", topic_id)
        
        history = [
            {"role": "ai", "content": f"Hello everyone, let's start our discussion. Our topic is {topic_title}."}
        ]
        
        print(f"🚀 Starting Self-Training Cycle for: {topic_title}")
        
        for i in range(turns):
            # 1. Candidate (Brain C) responds to Interviewer
            user_response = await candidate_brain.generate_response(topic_id, topic_title, history)
            history.append({"role": "user", "content": user_response}) # Brain C acts as 'user'
            
            # 2. Analyst (Brain B) evaluates Candidate
            analysis = await analyst_brain.analyze_participation(topic_id, user_response, history)
            
            # 3. Interviewer (Brain A) responds based on analysis
            ai_response = await interviewer_brain.generate_response(topic_id, user_response, history, analysis)
            history.append({"role": "ai", "content": ai_response})
            
            print(f"Turn {i+1} complete. Current Score: {analysis.get('score', 0)}")

        # Final Evaluation
        final_assessment = await analyst_brain.analyze_participation(topic_id, history[-2]["content"], history)
        
        log_entry = {
            "topic": topic_title,
            "transcript": history,
            "final_score": final_assessment.get("score"),
            "feedback": final_assessment.get("feedback")
        }
        self.training_logs.append(log_entry)
        
        return log_entry

    def get_topic(self, topic_id):
        return analyst_brain.raw_knowledge.get(topic_id)

    def get_all_topics(self):
        return analyst_brain.raw_knowledge

    async def generate_ai_response(self, topic_id, history, user_input):
        """
        Runs the LangGraph orchestration to process a turn.
        """
        initial_state = {
            "topic_id": topic_id,
            "history": history,
            "last_user_message": user_input,
            "current_persona": "AI Interviewer",
            "analysis": {},
            "next_action": "",
            "counter": len(history)
        }
        
        try:
            # Run graph
            final_state = await gd_graph.ainvoke(initial_state)
            
            last_msg = final_state["history"][-1]
            
            return {
                "candidate": "AI Interviewer",
                "message": last_msg["content"],
                "analysis": final_state["analysis"]
            }
        except Exception as e:
            import traceback
            with open("error.log", "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
            print(f"CRITICAL GRAPH ERROR: {e}")
            return {
                "candidate": "System",
                "message": "I apologize, but I encountered an internal error while processing your response. Please try again.",
                "analysis": {}
            }

    async def evaluate_performance(self, history, topic_id=None):
        """
        Final evaluation after the GD ends.
        """
        if not history:
            return {"score": 0, "feedback": "No conversation history found."}
            
        user_text = " ".join([m["content"] for m in history if m["role"] == "user"])
        
        # 1. Use provided topic_id if available and valid
        if topic_id and topic_id in analyst_brain.raw_knowledge:
            pass # topic_id is good
        else:
            # 2. Heuristic Detection from History (Smart Search)
            topic_id = "impact_of_social_media" # Default
            
            # Search all titles in knowledge base
            found = False
            full_text_lower = " ".join([m["content"].lower() for m in history[:3]]) # Check first few turns
            
            for key, data in analyst_brain.raw_knowledge.items():
                title = data.get("title", "").lower()
                # Basic fuzzy match: if significant part of title is in text
                # Ideally use RAG or embeddings, but string matching is faster for this count.
                if title and title in full_text_lower:
                    topic_id = key
                    found = True
                    break
            
            if not found:
                 # Fallback: Check for key phrases in keys or titles loosely
                 # This is a backup for when exact title isn't spoken
                 pass

        return await analyst_brain.analyze_participation(topic_id, user_text, history)

gd_service = GDService()
