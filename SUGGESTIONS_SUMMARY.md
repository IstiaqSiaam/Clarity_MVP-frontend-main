# Intelligent Suggestions Feature - Implementation Summary

## Overview

Implemented a rule-based intelligent suggestions system that analyzes mood trends and themes to provide personalized mental health recommendations and actionable insights.

**Current Implementation**: Rule-based expert system using algorithmic analysis
**Future Enhancement**: AI/LLM integration planned for advanced personalization

---

## 🤖 Suggestions Endpoint

### GET `/analytics/suggestions?days=30`

**Purpose**: Generate personalized recommendations based on mood patterns and theme analysis.

**Query Parameters**:

- `days` (optional): Number of days to analyze (7-90, default: 30)

**Authentication**: Required (Bearer token)

**Response Structure**:

```json
{
  "analysis_period": {
    "start_date": "2025-11-01",
    "end_date": "2025-12-01",
    "days": 30
  },
  "mood_summary": {
    "average_sentiment": 0.42,
    "mood_label": "positive",
    "trend": "improving",
    "trend_change": 0.15,
    "total_entries": 25
  },
  "suggestions": [
    {
      "category": "mood_improvement",
      "priority": "high",
      "title": "Consider Professional Support",
      "description": "Your recent entries show consistent negative emotions...",
      "action": "Schedule a consultation with a mental health professional"
    }
  ],
  "insights": [
    {
      "type": "mood_overview",
      "insight": "Your overall mood is positive with an average sentiment of 0.42."
    },
    {
      "type": "trend",
      "insight": "Great news! Your mood has been improving over this period (↑0.15)."
    }
  ],
  "top_themes": [
    {
      "theme": "work",
      "count": 12
    }
  ]
}
```

---

## 🎯 Suggestion Categories

### 1. **Mood Improvement** (Priority: High/Medium)

- **Triggered when**: Average sentiment < 0.0
- **Examples**:
  - Professional support recommendation (sentiment < -0.3)
  - Self-care activities
  - Focus on small wins
- **Actions**: Specific, actionable steps for mood improvement

### 2. **Alerts** (Priority: High)

- **Triggered when**: Mood declining by > 0.2 points
- **Purpose**: Early warning system for mental health concerns
- **Actions**: Reflect on stressors, reach out for support

### 3. **Positive Reinforcement** (Priority: Low)

- **Triggered when**:
  - Mood improving by > 0.2 points
  - 5+ positive theme occurrences
- **Purpose**: Celebrate wins, reinforce positive behaviors
- **Actions**: Identify what's working, continue positive patterns

### 4. **Stress Management** (Priority: High)

- **Triggered when**: Stress/anxiety themes appear 3+ times
- **Themes monitored**: stress, anxiety, worry, overwhelmed, pressure, burnout, fatigue, exhaustion
- **Actions**: Deep breathing, meditation, talking to trusted person

### 5. **Work-Life Balance** (Priority: Medium)

- **Triggered when**: Work themes appear 5+ times
- **Themes monitored**: work, career, job, workplace, professional
- **Actions**: Set boundaries, take breaks, prioritize non-work activities

### 6. **Relationships** (Priority: Medium)

- **Triggered when**: Relationship themes appear 3+ times
- **Themes monitored**: relationship, conflict, family, social, loneliness
- **Actions**: Reach out to friends/family, schedule quality time

### 7. **Journaling Habits** (Priority: Low)

- **Triggered when**: < 1 entry per week
- **Purpose**: Encourage regular journaling for better insights
- **Actions**: Aim for 3-4 entries/week, set reminders

---

## 📊 Insights Generation

### Types of Insights

#### 1. **Mood Overview**

- Overall sentiment and mood label
- Example: "Your overall mood is positive with an average sentiment of 0.42."

#### 2. **Trend Analysis**

- Mood improvement or decline detection
- Examples:
  - "Great news! Your mood has been improving (↑0.15)."
  - "Your mood has been declining recently (↓0.23)."
  - "Your mood has been relatively stable."

#### 3. **Dominant Theme**

- Most frequent theme identification
- Example: "'work' is your most frequent theme, appearing in 35% of your analyzed content."

#### 4. **Emotional Variability**

- Range of emotions experienced
- Examples:
  - Wide range (>1.2): "You've experienced a wide emotional range (from -0.8 to 0.7), which is normal and healthy."
  - Narrow range (<0.4): "Your emotions have been quite consistent. This could indicate stability or emotional suppression."

#### 5. **Positive Pattern Recognition**

- Identifies what themes correlate with positive moods
- Example: "When you feel good, you often write about 'family'. This might be a source of joy for you."

---

## 🧠 Algorithm Details

### Trend Detection

```python
# Compare first half vs second half of entries
mid_point = len(all_sentiments) // 2
recent_avg = sum(sentiments[mid_point:]) / len(sentiments[mid_point:])
earlier_avg = sum(sentiments[:mid_point]) / len(sentiments[:mid_point])
trend = recent_avg - earlier_avg

# Classification
if trend > 0.1:  # Improving
if trend < -0.1: # Declining
else:            # Stable
```

### Suggestion Prioritization

- **High Priority**:
  - Negative sentiment (< -0.3)
  - Mood declining (< -0.2)
  - Stress themes (3+ occurrences)
- **Medium Priority**:
  - Slightly negative mood (< 0.0)
  - Work-life balance issues (5+ work themes)
  - Relationship concerns (3+ themes)
- **Low Priority**:
  - Positive reinforcement
  - Journaling frequency suggestions

### Theme Pattern Matching

```python
negative_themes = {"stress", "anxiety", "worry", "overwhelmed", ...}
work_themes = {"work", "career", "job", "workplace", ...}
relationship_themes = {"relationship", "conflict", "family", ...}
positive_themes = {"happiness", "gratitude", "joy", "achievement", ...}
```

---

## 🎨 Use Cases

### 1. **Dashboard Widget**

Display top 3 suggestions with priority badges:

```jsx
<SuggestionCard priority="high">
  <Badge color="red">High Priority</Badge>
  <Title>Declining Mood Detected</Title>
  <Description>Your mood has declined by 0.23 points...</Description>
  <Action>Reflect on recent events or stressors</Action>
</SuggestionCard>
```

### 2. **Therapy Preparation**

Generate insights before therapy sessions:

- Print mood summary and trend
- Highlight dominant themes
- Show pattern recognitions

### 3. **Daily Check-in Notifications**

Send push notifications with personalized suggestions:

- "Your stress levels have been high. Try 10 minutes of meditation today."
- "You've been journaling less. Quick 5-minute entry?"

### 4. **Weekly Report Email**

Automated weekly summary with:

- Mood trend graph
- Top 5 suggestions
- Key insights
- Progress tracking

---

## 📈 Example Scenarios

### Scenario 1: User with Declining Mood

**Input**: 10 entries over 30 days, average sentiment dropped from 0.5 to -0.3

**Generated Suggestions**:

1. **[HIGH] Declining Mood Detected**: Mood declined by 0.8 points
2. **[HIGH] Consider Professional Support**: Consistent negative emotions
3. **[HIGH] Address Stress and Anxiety**: Stress themes appearing frequently
4. **[MEDIUM] Work-Life Balance Check**: Work dominating entries

**Insights**:

- Mood overview: "Your overall mood is negative"
- Trend: "Your mood has been declining recently (↓0.8)"
- Dominant theme: "'work' is your most frequent theme"

### Scenario 2: User with Improving Mood

**Input**: 20 entries, sentiment improving from -0.2 to 0.6

**Generated Suggestions**:

1. **[LOW] Keep Up the Good Work!**: Mood improved by 0.8 points
2. **[LOW] Celebrate Your Positivity**: Positive themes frequent
3. **[LOW] Journal More Regularly**: Encouraging consistency

**Insights**:

- Mood overview: "Your overall mood is positive"
- Trend: "Great news! Your mood has been improving (↑0.8)"
- Positive pattern: "When you feel good, you often write about 'gratitude'"

### Scenario 3: User with Work Stress

**Input**: 15 entries, "work" and "stress" themes appearing 8 and 6 times

**Generated Suggestions**:

1. **[HIGH] Address Stress and Anxiety**: Stress-related themes 6 times
2. **[MEDIUM] Work-Life Balance Check**: Work dominating entries (8 times)
3. **[MEDIUM] Practice Self-Care**: Need for balance

**Insights**:

- Dominant theme: "'work' is your most frequent theme (53%)"
- Emotional variability: Wide range indicating ups and downs

---

## 🔧 Configuration

### Thresholds (Customizable)

```python
# Mood thresholds
MOOD_VERY_NEGATIVE = -0.6
MOOD_NEGATIVE = -0.3
MOOD_NEUTRAL = -0.2 to 0.2
MOOD_POSITIVE = 0.2
MOOD_VERY_POSITIVE = 0.6

# Trend thresholds
TREND_DECLINING = -0.1
TREND_IMPROVING = 0.1

# Theme frequency thresholds
STRESS_THEME_THRESHOLD = 3
WORK_THEME_THRESHOLD = 5
RELATIONSHIP_THEME_THRESHOLD = 3
POSITIVE_THEME_THRESHOLD = 5

# Journaling frequency
MIN_ENTRIES_PER_WEEK = 1
```

---

## 🧪 Testing

### Test Script

```bash
cd apps/api
./test_suggestions.sh
```

**Test Coverage**:

- ✅ 7-day analysis
- ✅ 30-day analysis
- ✅ Suggestion generation
- ✅ Insight generation
- ✅ Theme integration
- ✅ Mood trend detection

### Manual Testing

```bash
# Get suggestions for last 7 days
curl -X GET "http://localhost:8000/analytics/suggestions?days=7" \
  -H "Authorization: Bearer $TOKEN"

# Get suggestions for last 30 days
curl -X GET "http://localhost:8000/analytics/suggestions?days=30" \
  -H "Authorization: Bearer $TOKEN"

# Maximum period (90 days)
curl -X GET "http://localhost:8000/analytics/suggestions?days=90" \
  -H "Authorization: Bearer $TOKEN"
```

---

## � Technical Architecture

### Current Implementation: Rule-Based Expert System

**Approach**: Algorithmic decision trees with predefined rules

**Components**:

1. **Statistical Analysis**
   - Sentiment averaging
   - Trend calculation (comparing first half vs second half of entries)
   - Theme frequency counting

2. **Pattern Matching**
   - Predefined theme categories (stress, work, relationships, etc.)
   - Threshold-based triggering
   - Priority assignment based on severity

3. **Conditional Logic**
   - If-then rules for suggestion generation
   - Multi-criteria evaluation
   - Template-based responses with dynamic data

**Why Rule-Based for MVP?**

- ✅ **Fast**: Instant responses, no API latency
- ✅ **Cost-Effective**: No AI API costs
- ✅ **Predictable**: Consistent, explainable results
- ✅ **Privacy-Friendly**: All processing happens in your infrastructure
- ✅ **Reliable**: No external dependencies or rate limits
- ✅ **Transparent**: Clear rules, easy to audit and improve

**Example Rule Logic**:

```python
# Mood-based rule
if avg_sentiment < -0.3:
    suggest("Consider Professional Support", priority="high")

# Trend-based rule
if trend < -0.2:
    suggest("Declining Mood Detected", priority="high")

# Theme-based rule
if stress_theme_count >= 3:
    suggest("Address Stress and Anxiety", priority="high")
```

---

## 🚀 Future Enhancements: AI/LLM Integration

### Planned AI Features

#### Phase 1: AI-Enhanced Descriptions

- [ ] Use GPT-4 to make suggestion descriptions more empathetic and natural
- [ ] Personalize language to user's writing style
- [ ] Generate contextually relevant examples in actions
- **Implementation**: Keep rule-based triggers, enhance with AI generation
- **Cost Impact**: ~$0.01-0.02 per suggestion request

#### Phase 2: LLM-Based Suggestions

- [ ] Full AI generation of suggestions based on journal analysis
- [ ] Context-aware recommendations using entire entry history
- [ ] Natural language conversation about suggestions
- [ ] User feedback loop for continuous improvement
- **Implementation**: OpenAI GPT-4 or local Llama 3 model
- **Cost Impact**: ~$0.05-0.10 per suggestion request

#### Phase 3: Advanced ML Features

- [ ] Predictive mood forecasting using ML models
- [ ] Trigger identification through pattern mining
- [ ] Personalized intervention timing
- [ ] Correlation analysis (sleep, exercise, social activity → mood)
- **Implementation**: Custom ML models (scikit-learn, TensorFlow)

#### Phase 4: Hybrid Intelligence

- [ ] Combine rule-based safety checks with AI creativity
- [ ] Therapist-in-the-loop AI (therapists can review/approve AI suggestions)
- [ ] User preference learning
- [ ] Domain-specific fine-tuned models on mental health data

### AI Integration Options

**Option A: OpenAI GPT-4** (Recommended for Production)

```python
import openai

async def generate_ai_suggestions(mood_data, themes, journal_entries):
    response = await openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{
            "role": "system",
            "content": "You are a compassionate mental health advisor..."
        }, {
            "role": "user",
            "content": f"Generate personalized suggestions for: {mood_data}"
        }]
    )
    return response.choices[0].message.content
```

**Pros**: High quality, empathetic, contextual
**Cons**: Costs money, requires API key, slower (1-3s)

**Option B: Local LLM (Ollama + Llama 3)**

```python
async def generate_local_suggestions(mood_data):
    response = await httpx.post("http://localhost:11434/api/generate",
        json={"model": "llama3", "prompt": prompt})
    return response.json()["response"]
```

**Pros**: Free, private, no external dependencies
**Cons**: Requires GPU, quality varies, maintenance overhead

**Option C: Hybrid Approach** (Best for Scale)

```python
async def generate_suggestions_hybrid(user_data):
    # 1. Use rules for critical/high-priority suggestions
    critical_suggestions = rule_based_analyzer(user_data)

    # 2. Use AI for personalized enhancement
    if user_data["premium_user"]:
        enhanced = await ai_enhance_suggestions(critical_suggestions)
        return enhanced

    # 3. Fallback to rules if AI fails
    return critical_suggestions
```

**Pros**: Fast + personalized, scalable, cost-controlled
**Cons**: More complex architecture

### Additional AI-Enabled Features

- [ ] Suggestion history tracking with ML-based effectiveness scoring
- [ ] A/B testing for different suggestion styles
- [ ] Multi-language support using translation APIs
- [ ] Voice-based suggestion delivery (text-to-speech)
- [ ] Integration with external wellness APIs
- [ ] Therapist-customizable suggestion templates
- [ ] Community-sourced suggestion crowdsourcing
- [ ] Integration with calendar for activity scheduling
- [ ] Goal setting and automated progress tracking
- [ ] Social support network recommendations
- [ ] Seasonal pattern detection and adjustment

---

## 📚 Related Documentation

- [Analytics & Search](./ANALYTICS_SEARCH_SUMMARY.md) - Mood trends and theme analysis
- [NLP Integration](./NLP_INTEGRATION_SUMMARY.md) - How sentiment is calculated
- [API README](./apps/api/README.md) - Complete API documentation

---

## ✅ Implementation Checklist

- [x] Suggestions endpoint created
- [x] Mood-based suggestion logic
- [x] Trend detection algorithm
- [x] Theme-based suggestions
- [x] Priority system (high/medium/low)
- [x] Insight generation
- [x] Pattern recognition
- [x] Test script created
- [x] Documentation completed
- [ ] Frontend components (pending)
- [ ] User feedback system (future)
- [ ] ML-based predictions (future)

---

**Status**: ✅ Complete and tested
**Date**: December 1, 2025
**Version**: 1.0.0
**API Endpoint**: `GET /analytics/suggestions?days={days}`
