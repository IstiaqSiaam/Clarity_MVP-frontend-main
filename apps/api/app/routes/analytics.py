# apps/api/app/routes/analytics.py
from fastapi import APIRouter, Depends, Query
from typing import List, Dict, Any, Annotated
from datetime import datetime, timedelta
from collections import Counter
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.auth import RequiresAuth
from app.core.database import get_database

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/mood-trend")
async def get_mood_trend(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth,
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze")
) -> Dict[str, Any]:
    """
    Get mood trend over specified number of days.
    
    Returns daily average sentiment scores and entry counts.
    """
    user_id = str(current_user.id)
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Query journal entries with analysis
    collection = db.journal_entries
    cursor = collection.find({
        "user_id": user_id,
        "created_at": {"$gte": start_date, "$lte": end_date},
        "analysis": {"$exists": True, "$ne": None}
    }).sort("created_at", 1)
    
    entries = await cursor.to_list(length=None)
    
    # Group by date
    daily_data: Dict[str, List[float]] = {}
    for entry in entries:
        date_key = entry["created_at"].strftime("%Y-%m-%d")
        sentiment = entry.get("analysis", {}).get("sentiment", 0.0)
        
        if date_key not in daily_data:
            daily_data[date_key] = []
        daily_data[date_key].append(sentiment)
    
    # Calculate daily averages
    trend_data = []
    for date_str in sorted(daily_data.keys()):
        sentiments = daily_data[date_str]
        avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0.0
        
        trend_data.append({
            "date": date_str,
            "average_sentiment": round(avg_sentiment, 2),
            "entry_count": len(sentiments),
            "mood_label": _get_mood_label(avg_sentiment)
        })
    
    # Calculate overall statistics
    all_sentiments = [s for sentiments in daily_data.values() for s in sentiments]
    overall_avg = sum(all_sentiments) / len(all_sentiments) if all_sentiments else 0.0
    
    return {
        "period": {
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "days": days
        },
        "overall_statistics": {
            "average_sentiment": round(overall_avg, 2),
            "total_entries": len(entries),
            "entries_with_analysis": len(all_sentiments),
            "mood_label": _get_mood_label(overall_avg)
        },
        "daily_trend": trend_data
    }


@router.get("/themes")
async def get_theme_analysis(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth,
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze")
) -> Dict[str, Any]:
    """
    Get theme analysis over specified number of days.
    
    Returns most common themes and their frequency.
    """
    user_id = str(current_user.id)
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Query journal entries with analysis
    collection = db.journal_entries
    cursor = collection.find({
        "user_id": user_id,
        "created_at": {"$gte": start_date, "$lte": end_date},
        "analysis": {"$exists": True, "$ne": None}
    })
    
    entries = await cursor.to_list(length=None)
    
    # Collect all themes
    all_themes = []
    positive_themes = []
    negative_themes = []
    neutral_themes = []
    
    for entry in entries:
        analysis = entry.get("analysis", {})
        themes = analysis.get("themes", [])
        sentiment = analysis.get("sentiment", 0.0)
        
        all_themes.extend(themes)
        
        # Categorize by sentiment
        if sentiment > 0.3:
            positive_themes.extend(themes)
        elif sentiment < -0.3:
            negative_themes.extend(themes)
        else:
            neutral_themes.extend(themes)
    
    # Count theme frequencies
    theme_counter = Counter(all_themes)
    positive_counter = Counter(positive_themes)
    negative_counter = Counter(negative_themes)
    
    return {
        "period": {
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "days": days
        },
        "statistics": {
            "total_entries": len(entries),
            "total_themes": len(all_themes),
            "unique_themes": len(theme_counter)
        },
        "top_themes": [
            {"theme": theme, "count": count, "percentage": round(count / len(all_themes) * 100, 1)}
            for theme, count in theme_counter.most_common(10)
        ] if all_themes else [],
        "positive_themes": [
            {"theme": theme, "count": count}
            for theme, count in positive_counter.most_common(5)
        ] if positive_themes else [],
        "negative_themes": [
            {"theme": theme, "count": count}
            for theme, count in negative_counter.most_common(5)
        ] if negative_themes else [],
        "theme_distribution": {
            "positive": len(positive_themes),
            "negative": len(negative_themes),
            "neutral": len(neutral_themes)
        }
    }


@router.get("/suggestions")
async def get_personalized_suggestions(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth,
    days: int = Query(30, ge=7, le=90, description="Number of days to analyze for suggestions")
) -> Dict[str, Any]:
    """
    Get personalized suggestions based on mood trends and themes.
    
    Analyzes recent journal entries to provide:
    - Mood improvement recommendations
    - Theme-based insights
    - Actionable wellness tips
    - Pattern recognition alerts
    """
    user_id = str(current_user.id)
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Query journal entries with analysis
    collection = db.journal_entries
    cursor = collection.find({
        "user_id": user_id,
        "created_at": {"$gte": start_date, "$lte": end_date},
        "analysis": {"$exists": True, "$ne": None}
    }).sort("created_at", 1)
    
    entries = await cursor.to_list(length=None)
    
    if not entries:
        return {
            "message": "Not enough data for suggestions. Start journaling to get personalized insights!",
            "suggestions": [],
            "insights": [],
            "mood_summary": None
        }
    
    # Analyze data
    all_sentiments = [entry["analysis"]["sentiment"] for entry in entries]
    all_themes = [theme for entry in entries for theme in entry["analysis"].get("themes", [])]
    
    # Calculate statistics
    avg_sentiment = sum(all_sentiments) / len(all_sentiments)
    theme_counter = Counter(all_themes)
    
    # Recent vs earlier sentiment comparison (trend detection)
    mid_point = len(all_sentiments) // 2
    recent_avg = sum(all_sentiments[mid_point:]) / len(all_sentiments[mid_point:]) if mid_point > 0 else avg_sentiment
    earlier_avg = sum(all_sentiments[:mid_point]) / len(all_sentiments[:mid_point]) if mid_point > 0 else avg_sentiment
    trend = recent_avg - earlier_avg
    
    # Generate suggestions
    suggestions = _generate_suggestions(
        avg_sentiment=avg_sentiment,
        trend=trend,
        top_themes=theme_counter.most_common(5),
        theme_counter=theme_counter,
        entry_count=len(entries),
        days=days
    )
    
    # Generate insights
    insights = _generate_insights(
        avg_sentiment=avg_sentiment,
        trend=trend,
        top_themes=theme_counter.most_common(10),
        entries=entries
    )
    
    return {
        "analysis_period": {
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "days": days
        },
        "mood_summary": {
            "average_sentiment": round(avg_sentiment, 2),
            "mood_label": _get_mood_label(avg_sentiment),
            "trend": "improving" if trend > 0.1 else "declining" if trend < -0.1 else "stable",
            "trend_change": round(trend, 2),
            "total_entries": len(entries)
        },
        "suggestions": suggestions,
        "insights": insights,
        "top_themes": [
            {"theme": theme, "count": count}
            for theme, count in theme_counter.most_common(5)
        ]
    }


def _generate_suggestions(
    avg_sentiment: float,
    trend: float,
    top_themes: List[tuple],
    theme_counter: Counter,
    entry_count: int,
    days: int
) -> List[Dict[str, Any]]:
    """Generate personalized suggestions based on analysis."""
    suggestions = []
    
    # Mood-based suggestions
    if avg_sentiment < -0.3:
        suggestions.append({
            "category": "mood_improvement",
            "priority": "high",
            "title": "Consider Professional Support",
            "description": "Your recent entries show consistent negative emotions. It might be helpful to talk with a therapist or counselor.",
            "action": "Schedule a consultation with a mental health professional"
        })
        suggestions.append({
            "category": "self_care",
            "priority": "high",
            "title": "Practice Self-Care Activities",
            "description": "Engage in activities that bring you joy: exercise, hobbies, time with loved ones, or creative pursuits.",
            "action": "Set aside 30 minutes daily for a self-care activity"
        })
    elif avg_sentiment < 0.0:
        suggestions.append({
            "category": "mood_improvement",
            "priority": "medium",
            "title": "Focus on Small Wins",
            "description": "Your mood has been somewhat low. Try celebrating small achievements to build positive momentum.",
            "action": "Write down 3 things you accomplished today, no matter how small"
        })
    
    # Trend-based suggestions
    if trend < -0.2:
        suggestions.append({
            "category": "alert",
            "priority": "high",
            "title": "Declining Mood Detected",
            "description": f"Your mood has declined by {abs(round(trend, 2))} points recently. Consider what might have changed.",
            "action": "Reflect on recent events or stressors. Consider reaching out for support."
        })
    elif trend > 0.2:
        suggestions.append({
            "category": "positive_reinforcement",
            "priority": "low",
            "title": "Keep Up the Good Work!",
            "description": f"Your mood has improved by {round(trend, 2)} points! Something you're doing is working.",
            "action": "Identify what positive changes you've made and continue them"
        })
    
    # Theme-based suggestions
    negative_themes = {
        "stress", "anxiety", "worry", "overwhelmed", "pressure", 
        "burnout", "fatigue", "exhaustion", "emotional_distress"
    }
    work_themes = {"work", "career", "job", "workplace", "professional"}
    relationship_themes = {"relationship", "conflict", "family", "social", "loneliness"}
    
    theme_list = [theme for theme, _ in top_themes]
    
    # Check for stress/anxiety
    stress_count = sum(theme_counter[theme] for theme in negative_themes if theme in theme_counter)
    if stress_count >= 3:
        suggestions.append({
            "category": "stress_management",
            "priority": "high",
            "title": "Address Stress and Anxiety",
            "description": f"Stress-related themes appear {stress_count} times in your entries. Time to address this.",
            "action": "Try: deep breathing exercises, meditation (10 min/day), or talk to someone you trust"
        })
    
    # Check for work-related issues
    work_count = sum(theme_counter[theme] for theme in work_themes if theme in theme_counter)
    if work_count >= 5:
        suggestions.append({
            "category": "work_life_balance",
            "priority": "medium",
            "title": "Work-Life Balance Check",
            "description": f"Work themes dominate your entries ({work_count} occurrences). Consider work-life boundaries.",
            "action": "Set clear work hours, take regular breaks, and prioritize non-work activities"
        })
    
    # Check for relationship issues
    relationship_count = sum(theme_counter[theme] for theme in relationship_themes if theme in theme_counter)
    if relationship_count >= 3:
        suggestions.append({
            "category": "relationships",
            "priority": "medium",
            "title": "Nurture Your Relationships",
            "description": f"Relationship themes appear frequently ({relationship_count} times). Consider strengthening connections.",
            "action": "Reach out to a friend or family member. Schedule quality time together."
        })
    
    # Positive theme reinforcement
    positive_themes_set = {"happiness", "gratitude", "joy", "achievement", "success", "growth"}
    positive_count = sum(theme_counter[theme] for theme in positive_themes_set if theme in theme_counter)
    if positive_count >= 5:
        suggestions.append({
            "category": "positive_reinforcement",
            "priority": "low",
            "title": "Celebrate Your Positivity",
            "description": f"You've written about positive experiences {positive_count} times! This is great for mental health.",
            "action": "Continue noting positive moments. Consider a gratitude practice."
        })
    
    # Journaling frequency suggestion
    if entry_count < (days / 7):  # Less than 1 entry per week
        suggestions.append({
            "category": "journaling_habits",
            "priority": "low",
            "title": "Journal More Regularly",
            "description": "Regular journaling helps track patterns and improves self-awareness.",
            "action": "Aim for 3-4 entries per week. Set a reminder if helpful."
        })
    
    return suggestions[:8]  # Return top 8 suggestions


def _generate_insights(
    avg_sentiment: float,
    trend: float,
    top_themes: List[tuple],
    entries: List[Dict]
) -> List[Dict[str, str]]:
    """Generate data-driven insights."""
    insights = []
    
    # Overall mood insight
    mood_label = _get_mood_label(avg_sentiment)
    insights.append({
        "type": "mood_overview",
        "insight": f"Your overall mood is {mood_label} with an average sentiment of {round(avg_sentiment, 2)}."
    })
    
    # Trend insight
    if trend > 0.1:
        insights.append({
            "type": "trend",
            "insight": f"Great news! Your mood has been improving over this period (↑{round(trend, 2)})."
        })
    elif trend < -0.1:
        insights.append({
            "type": "trend",
            "insight": f"Your mood has been declining recently (↓{round(abs(trend), 2)}). Consider what factors might be contributing."
        })
    else:
        insights.append({
            "type": "trend",
            "insight": "Your mood has been relatively stable during this period."
        })
    
    # Theme insights
    if top_themes:
        top_theme, top_count = top_themes[0]
        total_themes = sum(count for _, count in top_themes)
        percentage = round((top_count / total_themes) * 100, 1) if total_themes > 0 else 0
        
        insights.append({
            "type": "dominant_theme",
            "insight": f"'{top_theme}' is your most frequent theme, appearing in {percentage}% of your analyzed content."
        })
    
    # Emotional range insight
    sentiments = [entry["analysis"]["sentiment"] for entry in entries]
    sentiment_range = max(sentiments) - min(sentiments)
    if sentiment_range > 1.2:
        insights.append({
            "type": "emotional_variability",
            "insight": f"You've experienced a wide emotional range (from {round(min(sentiments), 2)} to {round(max(sentiments), 2)}), which is normal and healthy."
        })
    elif sentiment_range < 0.4:
        insights.append({
            "type": "emotional_stability",
            "insight": "Your emotions have been quite consistent. This could indicate stability or emotional suppression."
        })
    
    # Positive pattern recognition
    positive_entries = [e for e in entries if e["analysis"]["sentiment"] > 0.5]
    if positive_entries:
        positive_themes = [theme for e in positive_entries for theme in e["analysis"].get("themes", [])]
        if positive_themes:
            positive_counter = Counter(positive_themes)
            top_positive_theme = positive_counter.most_common(1)[0][0]
            insights.append({
                "type": "positive_pattern",
                "insight": f"When you feel good, you often write about '{top_positive_theme}'. This might be a source of joy for you."
            })
    
    return insights


def _get_mood_label(sentiment: float) -> str:
    """Convert sentiment score to mood label."""
    if sentiment >= 0.6:
        return "very_positive"
    elif sentiment >= 0.2:
        return "positive"
    elif sentiment >= -0.2:
        return "neutral"
    elif sentiment >= -0.6:
        return "negative"
    else:
        return "very_negative"
