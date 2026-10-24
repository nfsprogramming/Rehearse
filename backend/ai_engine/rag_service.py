import os
import json

class RAGService:
    def __init__(self):
        self.raw_knowledge = {}
        self.load_knowledge()

    def load_knowledge(self):
        json_path = os.path.join(os.path.dirname(__file__), "..", "data", "golden_knowledge.json")
        try:
            with open(json_path, "r") as f:
                data = json.load(f)["topics"]
                self.raw_knowledge = {}
                for category, topics in data.items():
                    if isinstance(topics, dict):
                        self.raw_knowledge.update(topics)
            print("✅ Loaded knowledge from JSON (Mock RAG).")
        except Exception as e:
            print(f"⚠️ Error loading knowledge: {e}")

    def initialize_knowledge(self, force=False):
        pass # No-op for mock

    def query_knowledge(self, topic_id, query, n_results=3):
        """Mock retrieval: returns all pros/cons for the topic."""
        topic_data = self.raw_knowledge.get(topic_id, {})
        pros = topic_data.get("golden_pros", [])
        cons = topic_data.get("golden_cons", [])
        
        background = topic_data.get("background", "")
        
        # Simple extraction - return everything for context
        context = []
        if background:
            context.append(f"Background: {background}")
        context.extend(pros)
        context.extend(cons)
        return context

rag_service = RAGService()
