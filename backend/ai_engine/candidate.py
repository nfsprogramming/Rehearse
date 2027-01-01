import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()

class CandidateBrain:
    """
    Brain C: The Simulated Candidate.
    Used for Self-Training loops to generate user-like responses.
    """
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash",
                google_api_key=api_key,
                temperature=0.8
            )
        else:
            print("⚠️ GOOGLE_API_KEY not found. Using Mock LLM for Candidate Brain.")
            from langchain_core.messages import AIMessage
            class MockLLM:
                async def ainvoke(self, input_data):
                    return AIMessage(content="I believe this topic requires careful consideration from both economic and social perspectives.")
            
            self.llm = MockLLM()

    async def generate_response(self, topic_id, topic_title, history):
        """
        Simulates a candidate participating in a GD.
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a candidate participating in a professional Group Discussion on the topic: '{topic_title}'.
            Your goal is to provide insightful, well-structured arguments. 
            You can take either a 'Pro' or 'Con' stance, or be balanced.
            
            RULES:
            1. Be concise but detailed.
            2. Sound like a human student/professional.
            3. Reference real-world examples if possible.
            4. Respond naturally to the AI Interviewer's previous points.
            """),
            ("human", "Conversation History: {history}\nWhat is your next point in the discussion?")
        ])

        chain = prompt | self.llm
        
        try:
            response = await chain.ainvoke({
                "topic_title": topic_title,
                "history": str(history[-5:])
            })
            return response.content
        except Exception as e:
            print(f"⚠️ Candidate Brain Error: {e}")
            return "I believe this topic has multiple facets that we need to consider carefully."

candidate_brain = CandidateBrain()
