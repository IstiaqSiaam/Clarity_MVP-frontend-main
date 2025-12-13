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



# ============================================================================
# GOAL ANALYTICS ENDPOINTS
# ============================================================================

@router.get("/goals/overview")
async def get_goals_overview(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> Dict[str, Any]:
    """
    Get overview of user's goal statistics.
    
    Returns:
    - Total goals by status
    - Completion rate
    - Average progress
    - Goals by category
    - Recently completed goals
    """
    user_id = current_user.id
    
    # Get all goals
    goals_collection = db.goals
    all_goals = await goals_collection.find({"user_id": user_id}).to_list(length=None)
    
    if not all_goals:
        return {
            "total_goals": 0,
            "by_status": {},
            "by_category": {},
            "completion_rate": 0.0,
            "average_progress": 0.0,
            "recently_completed": []
        }
    
    # Count by status
    status_counts = Counter(goal["status"] for goal in all_goals)
    
    # Count by category
    category_counts = Counter(goal["category"] for goal in all_goals)
    
    # Calculate completion rate
    completed_count = status_counts.get("completed", 0)
    completion_rate = (completed_count / len(all_goals)) * 100 if all_goals else 0.0
    
    # Calculate average progress for active goals
    active_goals = [g for g in all_goals if g["status"] == "active"]
    average_progress = sum(g["progress"] for g in active_goals) / len(active_goals) if active_goals else 0.0
    
    # Get recently completed goals (last 5)
    completed_goals = [g for g in all_goals if g["status"] == "completed" and g.get("completed_at")]
    completed_goals.sort(key=lambda x: x.get("completed_at", datetime.min), reverse=True)
    recently_completed = [
        {
            "id": str(g["_id"]),
            "title": g["title"],
            "category": g["category"],
            "completed_at": g["completed_at"].isoformat(),
            "days_to_complete": (g["completed_at"] - g["created_at"]).days
        }
        for g in completed_goals[:5]
    ]
    
    return {
        "total_goals": len(all_goals),
        "by_status": dict(status_counts),
        "by_category": dict(category_counts),
        "completion_rate": round(completion_rate, 2),
        "average_progress": round(average_progress, 2),
        "recently_completed": recently_completed
    }


@router.get("/goals/completion-rates")
async def get_goal_completion_rates(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> Dict[str, Any]:
    """
    Analyze goal completion rates by category and time period.
    
    Returns completion rates broken down by:
    - Category
    - Monthly trend
    - Average time to completion
    """
    user_id = current_user.id
    
    goals_collection = db.goals
    all_goals = await goals_collection.find({"user_id": user_id}).to_list(length=None)
    
    if not all_goals:
        return {
            "by_category": {},
            "monthly_trend": [],
            "average_days_to_complete": 0,
            "fastest_completions": [],
            "slowest_completions": []
        }
    
    # Completion rate by category
    category_stats = {}
    for category in set(g["category"] for g in all_goals):
        category_goals = [g for g in all_goals if g["category"] == category]
        completed = len([g for g in category_goals if g["status"] == "completed"])
        total = len(category_goals)
        category_stats[category] = {
            "total": total,
            "completed": completed,
            "completion_rate": round((completed / total * 100) if total > 0 else 0, 2)
        }
    
    # Monthly completion trend (last 6 months)
    completed_goals = [g for g in all_goals if g["status"] == "completed" and g.get("completed_at")]
    monthly_data = {}
    
    for goal in completed_goals:
        month_key = goal["completed_at"].strftime("%Y-%m")
        if month_key not in monthly_data:
            monthly_data[month_key] = 0
        monthly_data[month_key] += 1
    
    # Sort by month and get last 6 months
    monthly_trend = [
        {"month": month, "completed": count}
        for month, count in sorted(monthly_data.items())[-6:]
    ]
    
    # Calculate average days to complete
    completion_times = []
    for goal in completed_goals:
        if goal.get("completed_at") and goal.get("created_at"):
            days = (goal["completed_at"] - goal["created_at"]).days
            completion_times.append({
                "goal_id": str(goal["_id"]),
                "title": goal["title"],
                "category": goal["category"],
                "days": days
            })
    
    avg_days = sum(ct["days"] for ct in completion_times) / len(completion_times) if completion_times else 0
    
    # Get fastest and slowest completions
    completion_times.sort(key=lambda x: x["days"])
    fastest = completion_times[:3] if len(completion_times) >= 3 else completion_times
    slowest = completion_times[-3:] if len(completion_times) >= 3 else []
    slowest.reverse()
    
    return {
        "by_category": category_stats,
        "monthly_trend": monthly_trend,
        "average_days_to_complete": round(avg_days, 1),
        "fastest_completions": fastest,
        "slowest_completions": slowest
    }


@router.get("/goals/progress-velocity")
async def get_goal_progress_velocity(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> Dict[str, Any]:
    """
    Analyze progress velocity for active goals.
    
    Returns:
    - Progress per week for each active goal
    - Stalled goals (no progress in 2+ weeks)
    - Fast-moving goals (high velocity)
    - Projected completion dates
    """
    user_id = current_user.id
    
    goals_collection = db.goals
    progress_collection = db.goal_progress
    
    # Get active goals
    active_goals = await goals_collection.find({
        "user_id": user_id,
        "status": "active"
    }).to_list(length=None)
    
    if not active_goals:
        return {
            "active_goals_analysis": [],
            "stalled_goals": [],
            "fast_moving_goals": [],
            "on_track_goals": []
        }
    
    goal_velocities = []
    
    for goal in active_goals:
        goal_id = str(goal["_id"])
        
        # Get progress history
        progress_history = await progress_collection.find({
            "goal_id": goal_id
        }).sort("created_at", 1).to_list(length=None)
        
        if len(progress_history) < 2:
            # Not enough data to calculate velocity
            velocity = 0
            last_update_days = (datetime.utcnow() - goal["created_at"]).days
        else:
            # Calculate velocity (progress per week)
            first_update = progress_history[0]
            last_update = progress_history[-1]
            
            days_between = (last_update["created_at"] - first_update["created_at"]).days
            if days_between == 0:
                days_between = 1
            
            progress_change = last_update["progress"] - first_update["progress"]
            velocity = (progress_change / days_between) * 7  # Progress per week
            
            last_update_days = (datetime.utcnow() - last_update["created_at"]).days
        
        # Calculate projected completion
        remaining_progress = 100 - goal["progress"]
        if velocity > 0:
            weeks_to_complete = remaining_progress / velocity
            projected_date = datetime.utcnow() + timedelta(weeks=weeks_to_complete)
        else:
            projected_date = None
        
        goal_velocities.append({
            "id": goal_id,
            "title": goal["title"],
            "category": goal["category"],
            "current_progress": goal["progress"],
            "velocity": round(velocity, 2),
            "last_update_days_ago": last_update_days,
            "projected_completion": projected_date.isoformat() if projected_date else None,
            "updates_count": len(progress_history)
        })
    
    # Categorize goals
    stalled = [g for g in goal_velocities if g["last_update_days_ago"] >= 14]
    fast_moving = [g for g in goal_velocities if g["velocity"] >= 10]
    on_track = [g for g in goal_velocities if 0 < g["velocity"] < 10 and g["last_update_days_ago"] < 14]
    
    return {
        "active_goals_analysis": goal_velocities,
        "stalled_goals": stalled,
        "fast_moving_goals": fast_moving,
        "on_track_goals": on_track
    }


@router.get("/goals/mood-correlation")
async def get_goal_mood_correlation(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth,
    days: int = Query(30, ge=7, le=365, description="Number of days to analyze")
) -> Dict[str, Any]:
    """
    Analyze correlation between goal progress and mood/sentiment.
    
    Returns:
    - Average mood on days with goal progress
    - Average mood on days without goal progress
    - Correlation insights
    - Goal progress linked to journal entries
    """
    user_id = current_user.id
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get journal entries with sentiment analysis
    journals_collection = db.journal_entries
    journal_entries = await journals_collection.find({
        "user_id": str(user_id),
        "created_at": {"$gte": start_date, "$lte": end_date},
        "analysis": {"$exists": True, "$ne": None}
    }).to_list(length=None)
    
    # Get goal progress updates in the same period
    progress_collection = db.goal_progress
    progress_updates = await progress_collection.find({
        "user_id": user_id,
        "created_at": {"$gte": start_date, "$lte": end_date}
    }).to_list(length=None)
    
    if not journal_entries:
        return {
            "error": "Not enough journal entries with sentiment analysis",
            "days_analyzed": days,
            "journal_entries_found": 0
        }
    
    # Group by date
    daily_sentiment = {}
    daily_progress = {}
    
    for entry in journal_entries:
        date_key = entry["created_at"].strftime("%Y-%m-%d")
        sentiment = entry.get("analysis", {}).get("sentiment", 0.0)
        
        if date_key not in daily_sentiment:
            daily_sentiment[date_key] = []
        daily_sentiment[date_key].append(sentiment)
    
    for update in progress_updates:
        date_key = update["created_at"].strftime("%Y-%m-%d")
        if date_key not in daily_progress:
            daily_progress[date_key] = []
        daily_progress[date_key].append(update["progress"])
    
    # Calculate average sentiments
    days_with_progress = [date for date in daily_progress.keys() if date in daily_sentiment]
    days_without_progress = [date for date in daily_sentiment.keys() if date not in daily_progress]
    
    sentiment_with_progress = []
    for date in days_with_progress:
        avg_sentiment = sum(daily_sentiment[date]) / len(daily_sentiment[date])
        sentiment_with_progress.append(avg_sentiment)
    
    sentiment_without_progress = []
    for date in days_without_progress:
        avg_sentiment = sum(daily_sentiment[date]) / len(daily_sentiment[date])
        sentiment_without_progress.append(avg_sentiment)
    
    avg_sentiment_with = sum(sentiment_with_progress) / len(sentiment_with_progress) if sentiment_with_progress else 0
    avg_sentiment_without = sum(sentiment_without_progress) / len(sentiment_without_progress) if sentiment_without_progress else 0
    
    # Calculate correlation strength
    sentiment_difference = avg_sentiment_with - avg_sentiment_without
    
    # Generate insights
    insights = []
    if abs(sentiment_difference) > 0.2:
        if sentiment_difference > 0:
            insights.append({
                "type": "positive_correlation",
                "insight": f"Your mood tends to be {round(abs(sentiment_difference) * 100, 1)}% better on days when you update your goals. Keep up the momentum!"
            })
        else:
            insights.append({
                "type": "negative_correlation",
                "insight": "You tend to update goals more on challenging days. This shows great commitment to growth during difficult times."
            })
    else:
        insights.append({
            "type": "neutral_correlation",
            "insight": "Your goal progress and mood appear independent. You're maintaining consistency regardless of how you feel!"
        })
    
    # Find progress updates linked to journal entries
    linked_progress = [p for p in progress_updates if p.get("journal_entry_id")]
    
    return {
        "days_analyzed": days,
        "days_with_goal_progress": len(days_with_progress),
        "days_without_goal_progress": len(days_without_progress),
        "average_sentiment_with_progress": round(avg_sentiment_with, 3),
        "average_sentiment_without_progress": round(avg_sentiment_without, 3),
        "sentiment_difference": round(sentiment_difference, 3),
        "correlation_strength": "strong" if abs(sentiment_difference) > 0.3 else "moderate" if abs(sentiment_difference) > 0.15 else "weak",
        "insights": insights,
        "progress_updates_linked_to_journal": len(linked_progress),
        "total_progress_updates": len(progress_updates)
    }


@router.get("/goals/insights")
async def get_goal_insights(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    current_user: RequiresAuth
) -> Dict[str, Any]:
    """
    Generate actionable insights about user's goal patterns.
    
    Returns personalized recommendations based on:
    - Goal setting patterns
    - Completion success by category
    - Progress consistency
    - Best performing goal types
    """
    user_id = current_user.id
    
    goals_collection = db.goals
    progress_collection = db.goal_progress
    
    # Get all goals
    all_goals = await goals_collection.find({"user_id": user_id}).to_list(length=None)
    
    if not all_goals:
        return {
            "insights": [{
                "type": "getting_started",
                "title": "Start Your Goal Journey",
                "message": "You haven't set any goals yet. Start by creating a goal that matters to you!",
                "priority": "high"
            }]
        }
    
    insights = []
    
    # Insight 1: Most successful category
    completed_goals = [g for g in all_goals if g["status"] == "completed"]
    if completed_goals:
        category_success = Counter(g["category"] for g in completed_goals)
        best_category = category_success.most_common(1)[0][0]
        insights.append({
            "type": "category_strength",
            "title": "Your Strength Area",
            "message": f"You're most successful with {best_category.replace('_', ' ')} goals. Consider setting more in this area!",
            "priority": "medium"
        })
    
    # Insight 2: Stalled goals detection
    active_goals = [g for g in all_goals if g["status"] == "active"]
    stalled_count = 0
    
    for goal in active_goals:
        progress_history = await progress_collection.find({
            "goal_id": str(goal["_id"])
        }).sort("created_at", -1).limit(1).to_list(length=1)
        
        if progress_history:
            days_since_update = (datetime.utcnow() - progress_history[0]["created_at"]).days
            if days_since_update >= 14:
                stalled_count += 1
        elif (datetime.utcnow() - goal["created_at"]).days >= 14:
            stalled_count += 1
    
    if stalled_count > 0:
        insights.append({
            "type": "stalled_goals",
            "title": "Goals Need Attention",
            "message": f"You have {stalled_count} goal(s) without progress in 2+ weeks. Small steps forward matter!",
            "priority": "high"
        })
    
    # Insight 3: Goal load analysis
    if len(active_goals) > 5:
        insights.append({
            "type": "goal_overload",
            "title": "Consider Focusing",
            "message": f"You have {len(active_goals)} active goals. Research shows focusing on 3-5 goals increases success rates.",
            "priority": "medium"
        })
    elif len(active_goals) == 0 and len(completed_goals) > 0:
        insights.append({
            "type": "ready_for_more",
            "title": "Ready for New Challenges",
            "message": "You've completed goals but have none active. Time to set a new challenge!",
            "priority": "high"
        })
    
    # Insight 4: Completion rate
    if len(all_goals) >= 3:
        completion_rate = (len(completed_goals) / len(all_goals)) * 100
        if completion_rate >= 60:
            insights.append({
                "type": "high_achiever",
                "title": "Excellent Progress",
                "message": f"You've completed {round(completion_rate, 1)}% of your goals. You're building great momentum!",
                "priority": "low"
            })
        elif completion_rate < 30:
            insights.append({
                "type": "completion_challenge",
                "title": "Adjust Your Approach",
                "message": "Your completion rate is lower than average. Try setting smaller, more achievable milestones.",
                "priority": "high"
            })
    
    # Insight 5: Milestone usage
    goals_with_milestones = [g for g in all_goals if g.get("milestones")]
    if len(goals_with_milestones) == 0 and len(all_goals) >= 2:
        insights.append({
            "type": "use_milestones",
            "title": "Try Breaking Down Goals",
            "message": "Add milestones to your goals! They make progress more visible and increase completion rates by 40%.",
            "priority": "medium"
        })
    
    # Insight 6: Progress consistency
    all_progress = await progress_collection.find({
        "user_id": user_id
    }).sort("created_at", -1).limit(30).to_list(length=30)
    
    if len(all_progress) >= 5:
        recent_dates = [p["created_at"] for p in all_progress[:5]]
        if len(recent_dates) >= 2:
            avg_days_between = sum(
                (recent_dates[i] - recent_dates[i+1]).days 
                for i in range(len(recent_dates)-1)
            ) / (len(recent_dates) - 1)
            
            if avg_days_between <= 3:
                insights.append({
                    "type": "consistent_tracker",
                    "title": "Consistency Champion",
                    "message": "You're updating goals regularly! This consistency is key to long-term success.",
                    "priority": "low"
                })
    
    # Sort by priority
    priority_order = {"high": 0, "medium": 1, "low": 2}
    insights.sort(key=lambda x: priority_order.get(x["priority"], 3))
    
    return {
        "insights": insights,
        "total_goals": len(all_goals),
        "active_goals": len(active_goals),
        "completed_goals": len(completed_goals)
    }
