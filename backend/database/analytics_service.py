from datetime import datetime, timedelta
from .db_service import db

class AnalyticsService:
    """
    Service for generating analytics and insights from interview data.
    """
    
    def get_performance_summary(self, user_id, days=30):
        """
        Get performance summary for the last N days.
        """
        sessions = db.get_recent_sessions(user_id, limit=100)
        
        since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        
        sessions = [s for s in sessions if s["timestamp"] >= since]
        
        if not sessions:
            return {
                "total_sessions": 0,
                "average_score": 0,
                "improvement_trend": 0,
                "best_category": "N/A",
                "needs_improvement": "N/A"
            }
        
        # Calculate metrics
        total_sessions = len(sessions)
        scores = [s.get('score', 0) for s in sessions]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        # Calculate trend (compare first half vs second half)
        mid = len(scores) // 2
        if mid > 0:
            recent_avg = sum(scores[:mid]) / mid
            older_avg = sum(scores[mid:]) / (len(scores) - mid)
            improvement = recent_avg - older_avg
        else:
            improvement = 0
        
        # Category analysis
        categories = {}
        for session in sessions:
            cat = session.get('type', 'unknown')
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(session.get('score', 0))
        
        best_cat = max(categories.items(), key=lambda x: sum(x[1])/len(x[1]) if x[1] else 0)[0] if categories else "N/A"
        worst_cat = min(categories.items(), key=lambda x: sum(x[1])/len(x[1]) if x[1] else 0)[0] if categories else "N/A"
        
        return {
            "total_sessions": total_sessions,
            "average_score": round(avg_score, 2),
            "improvement_trend": round(improvement, 2),
            "best_category": best_cat,
            "needs_improvement": worst_cat,
            "category_breakdown": {k: round(sum(v)/len(v), 2) for k, v in categories.items()}
        }
    
    def get_detailed_metrics(self, user_id, session_type=None):
        """
        Get detailed metrics breakdown.
        """
        sessions = db.get_recent_sessions(user_id, limit=100)
        
        if session_type:
            sessions = [s for s in sessions if s.get('type') == session_type]
        
        if not sessions:
            return {}
        
        # Aggregate metrics
        all_metrics = {}
        for session in sessions:
            metrics = session.get('metrics', {})
            for key, value in metrics.items():
                if isinstance(value, (int, float)):
                    if key not in all_metrics:
                        all_metrics[key] = []
                    all_metrics[key].append(value)
        
        # Calculate averages
        avg_metrics = {k: round(sum(v)/len(v), 2) for k, v in all_metrics.items()}
        
        return {
            "session_count": len(sessions),
            "average_metrics": avg_metrics,
            "latest_session": sessions[0] if sessions else None
        }
    
    def get_timeline_data(self, user_id, limit=20):
        """
        Get timeline data for charts.
        """
        sessions = db.get_recent_sessions(user_id, limit=limit)
        sessions.reverse()  # Oldest first for timeline
        
        timeline = []
        for session in sessions:
            timeline.append({
                "timestamp": session.get('timestamp', ''),
                "score": session.get('score', 0),
                "type": session.get('type', 'unknown')
            })
        
        return timeline
    
    def get_strengths_and_weaknesses(self, user_id):
        """
        Identify strengths and weaknesses based on metrics.
        """
        sessions = db.get_recent_sessions(user_id, limit=50)
        
        if not sessions:
            return {"strengths": [], "weaknesses": []}
        
        # Collect all metric scores
        metric_scores = {}
        for session in sessions:
            metrics = session.get('metrics', {})
            for key, value in metrics.items():
                if isinstance(value, (int, float)):
                    if key not in metric_scores:
                        metric_scores[key] = []
                    metric_scores[key].append(value)
        
        # Calculate averages and identify strengths/weaknesses
        metric_averages = {k: sum(v)/len(v) for k, v in metric_scores.items()}
        
        strengths = [k for k, v in metric_averages.items() if v >= 75]
        weaknesses = [k for k, v in metric_averages.items() if v < 60]
        
        return {
            "strengths": strengths[:5],  # Top 5
            "weaknesses": weaknesses[:5],  # Top 5
            "all_metrics": metric_averages
        }

# Singleton instance
analytics_service = AnalyticsService()
