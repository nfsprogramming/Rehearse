import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from .analyst import analyst_brain
from dotenv import load_dotenv

load_dotenv()

class InterviewerBrain:
    """
    Brain A: The Interacting Agent (Policy Model).
    Focuses on turn-taking, follow-up questions, and nudging based on Brain B's analysis.
    """
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash",
                google_api_key=api_key,
                temperature=0.7
            )
        else:
            from langchain_core.messages import AIMessage
            class MockLLM:
                async def ainvoke(self, input_data):
                    return AIMessage(content="That is a valid point. However, have we considered the economic implications as well?")
            
            self.llm = MockLLM()

    async def generate_response(self, topic_id, user_message, history, analysis):
        """
        Policy Model: Decides what to say next.
        It uses the 'missing_points' from the Analyst to guide the user.
        """
        
        # Build prompt including Brain B's feedback
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are the 'Interviewer Brain' (Brain A) in a Group Discussion.
            Your goal is to keep the discussion engaging, professional, and insightful.
            
            ANALYST FEEDBACK (Brain B):
            - Missing points for the user: {missing_points}
            - Suggested feedback: {feedback}
            
            CONSTITUTIONAL RULES:
            1. If the user missed a key point, nudge them toward it using a 'devil's advocate' approach.
            2. Keep responses concise and focused on 'turn-taking'.
            3. Do not lecture; be a fellow participant or a moderator.
            """),
            ("human", "Discussion Topic: {topic_title}\nUser's Message: {user_message}\nConversation History: {history}")
        ])

        topic_title = analyst_brain.raw_knowledge.get(topic_id, {}).get("title", topic_id)
        
        chain = prompt | self.llm
        
        try:
            response = await chain.ainvoke({
                "missing_points": ", ".join(analysis.get("missing_points", [])),
                "feedback": analysis.get("feedback", ""),
                "topic_title": topic_title,
                "user_message": user_message,
                "history": str(history[-5:]) # Last 5 turns for context
            })
            
            return response.content
        except Exception as e:
            print(f"⚠️ Interviewer Brain Error: {e}")
            return "That's an interesting perspective. Since I'm having a bit of trouble connecting to my knowledge base right now, could you elaborate more on your last point?"

interviewer_brain = InterviewerBrain()
