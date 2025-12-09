# apps/nlp_service/nlp/worker/jobs.py
import os
import asyncio
import httpx
from typing import Optional
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

# External NLP API configuration
NLP_API_URL = os.getenv("NLP_API_URL", "http://36.255.68.49:5000/analyze")
NLP_API_TIMEOUT = int(os.getenv("NLP_API_TIMEOUT", "30"))  # seconds

# OpenRouter API configuration
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_SITE_URL = "https://clarity-journal.app"  # Your app's URL for OpenRouter
OPENROUTER_APP_NAME = "Clarity Journal"  # Your app's name for OpenRouter
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.1-8b-instruct:free")

# NLP Service Selection: "openrouter" or "external"
NLP_SERVICE = os.getenv("NLP_SERVICE", "openrouter")

# MongoDB configuration
MONGO_URL = os.getenv("MONGO_URL", "mongodb://clarity:clarity@mongo:27017/clarity")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "clarity")


def parse_sentiment(sentiment_str: str) -> float:
    """
    Parse sentiment string from API to float score.
    
    API returns: "POSITIVE (1.0)", "NEGATIVE (1.0)", "NEUTRAL (0.5)"
    We need to return: -1.0 to 1.0 scale
    
    Args:
        sentiment_str: Sentiment string from API (e.g., "POSITIVE (1.0)")
        
    Returns:
        Float between -1.0 and 1.0
    """
    sentiment_str = sentiment_str.upper()
    
    if "POSITIVE" in sentiment_str:
        return 0.8  # Positive sentiment
    elif "NEGATIVE" in sentiment_str:
        return -0.8  # Negative sentiment
    elif "NEUTRAL" in sentiment_str:
        return 0.0  # Neutral
    else:
        # Fallback: try to extract number from parentheses
        try:
            import re
            match = re.search(r'\(([0-9.]+)\)', sentiment_str)
            if match:
                score = float(match.group(1))
                # Assume it's already normalized or normalize it
                if "NEGATIVE" in sentiment_str:
                    return -abs(score)
                return score
        except:
            pass
    
    return 0.0  # Default to neutral if parsing fails


async def analyze_text_openrouter(text: str) -> dict:
    """
    Call OpenRouter API to analyze text using LLM.
    
    Args:
        text: Journal entry text to analyze
        
    Returns:
        dict with sentiment, themes, summary
    """
    if not OPENROUTER_API_KEY:
        print("⚠️ OPENROUTER_API_KEY not set, falling back to default analysis")
        return {
            "sentiment": 0.0,
            "themes": ["journal"],
            "summary": text[:200]
        }
    
    # Create a structured prompt for the LLM
    system_prompt = """You are an expert psychological analyst. Analyze the given journal entry and return a JSON response with:
1. sentiment: A float between -1.0 (very negative) and 1.0 (very positive)
2. themes: An array of 2-5 relevant themes/topics (e.g., "work", "relationships", "health", "stress", "achievement", "family", "anxiety", "gratitude", etc.)
3. summary: A brief 1-2 sentence summary of the entry

Return ONLY valid JSON, no additional text."""

    user_prompt = f"""Analyze this journal entry:

{text}

Return JSON with sentiment (float -1.0 to 1.0), themes (array of strings), and summary (string)."""

    try:
        async with httpx.AsyncClient(timeout=NLP_API_TIMEOUT) as client:
            response = await client.post(
                OPENROUTER_API_URL,
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.3,  # Lower temperature for more consistent analysis
                    "max_tokens": 500
                },
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    # "HTTP-Referer": OPENROUTER_SITE_URL,
                    # "X-Title": OPENROUTER_APP_NAME
                }
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Extract the LLM response
            llm_response = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            
            # Parse the JSON response from LLM
            import json
            try:
                # Try to extract JSON from markdown code blocks if present
                if "```json" in llm_response:
                    llm_response = llm_response.split("```json")[1].split("```")[0].strip()
                elif "```" in llm_response:
                    llm_response = llm_response.split("```")[1].split("```")[0].strip()
                
                analysis = json.loads(llm_response)
                
                # Validate and normalize the response
                sentiment = float(analysis.get("sentiment", 0.0))
                sentiment = max(-1.0, min(1.0, sentiment))  # Clamp between -1 and 1
                
                themes = analysis.get("themes", [])
                if not isinstance(themes, list):
                    themes = ["journal"]
                themes = [str(t).lower() for t in themes[:5]]  # Max 5 themes
                
                summary = str(analysis.get("summary", text[:200]))
                
                return {
                    "sentiment": sentiment,
                    "themes": themes if themes else ["journal"],
                    "summary": summary
                }
                
            except json.JSONDecodeError as e:
                print(f"⚠️ Failed to parse LLM JSON response: {e}")
                print(f"   Raw response: {llm_response[:200]}")
                # Fallback to basic analysis
                return {
                    "sentiment": 0.0,
                    "themes": ["journal"],
                    "summary": text[:200]
                }
            
    except httpx.TimeoutException:
        print(f"⚠️ OpenRouter API timeout after {NLP_API_TIMEOUT}s")
        return {
            "sentiment": 0.0,
            "themes": ["journal"],
            "summary": text[:200]
        }
    except httpx.HTTPError as e:
        print(f"⚠️ OpenRouter API HTTP error: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"   Status Code: {e.response.status_code}")
            print(f"   Response Body: {e.response.text[:500]}")
        return {
            "sentiment": 0.0,
            "themes": ["journal"],
            "summary": text[:200]
        }
    except Exception as e:
        print(f"⚠️ OpenRouter API unexpected error: {e}")
        return {
            "sentiment": 0.0,
            "themes": ["journal"],
            "summary": text[:200]
        }


async def analyze_text(text: str) -> dict:
    """
    Call external NLP API to analyze text.
    
    Args:
        text: Journal entry text to analyze
        
    Returns:
        dict with sentiment, themes, summary
    """
    try:
        async with httpx.AsyncClient(timeout=NLP_API_TIMEOUT) as client:
            response = await client.post(
                NLP_API_URL,
                json={"text": text},
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Parse the response
            sentiment_str = data.get("sentiment", "NEUTRAL (0.0)")
            sentiment_score = parse_sentiment(sentiment_str)
            
            return {
                "sentiment": sentiment_score,
                "themes": data.get("themes", []),
                "summary": data.get("summary", text[:200])
            }
            
    except httpx.TimeoutException:
        print(f"⚠️ NLP API timeout after {NLP_API_TIMEOUT}s")
        return {
            "sentiment": 0.0,
            "themes": ["journal"],
            "summary": text[:200]
        }
    except httpx.HTTPError as e:
        print(f"⚠️ NLP API HTTP error: {e}")
        return {
            "sentiment": 0.0,
            "themes": ["journal"],
            "summary": text[:200]
        }
    except Exception as e:
        print(f"⚠️ NLP API unexpected error: {e}")
        return {
            "sentiment": 0.0,
            "themes": ["journal"],
            "summary": text[:200]
        }


def analyze_text_sync(text: str) -> dict:
    """RQ-friendly synchronous wrapper for external NLP service"""
    return asyncio.run(analyze_text(text))


def analyze_text_openrouter_sync(text: str) -> dict:
    """RQ-friendly synchronous wrapper for OpenRouter"""
    return asyncio.run(analyze_text_openrouter(text))


async def store_analysis_in_mongodb(entry_id: str, analysis_data: dict) -> bool:
    """
    Store analysis results in MongoDB.
    
    Args:
        entry_id: Journal entry ID
        analysis_data: Analysis results (sentiment, themes, summary)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient(MONGO_URL)
        db = client[MONGO_DB_NAME]
        collection = db.journal_entries
        
        # Prepare analysis document
        analysis_doc = {
            "sentiment": analysis_data.get("sentiment", 0.0),
            "themes": analysis_data.get("themes", []),
            "summary": analysis_data.get("summary", ""),
            "analyzed_at": datetime.utcnow()
        }
        
        # Update the journal entry
        result = await collection.update_one(
            {"_id": ObjectId(entry_id)},
            {"$set": {
                "analysis": analysis_doc,
                "updated_at": datetime.utcnow()
            }}
        )
        
        client.close()
        
        if result.modified_count > 0:
            print(f"✓ Stored analysis in MongoDB for entry {entry_id}")
            return True
        else:
            print(f"⚠️ Entry {entry_id} not found in MongoDB")
            return False
            
    except Exception as e:
        print(f"❌ Failed to store analysis in MongoDB: {e}")
        return False


def store_analysis_sync(entry_id: str, analysis_data: dict) -> bool:
    """Synchronous wrapper for storing analysis"""
    return asyncio.run(store_analysis_in_mongodb(entry_id, analysis_data))


def analyze_journal_entry(event_data: dict) -> dict:
    """
    Analyze a journal entry from the queue using configured NLP service.
    Then store the results in MongoDB.
    
    Args:
        event_data: JournalEntryCreatedEvent data
        
    Returns:
        Analysis results (sentiment, themes, summary)
    """
    entry_id = event_data.get("entry_id")
    user_id = event_data.get("user_id")
    text = event_data.get("text", "")
    
    print(f"📝 Analyzing journal entry: {entry_id}")
    print(f"   Text preview: {text[:100]}...")
    
    # Choose NLP service based on configuration
    if NLP_SERVICE.lower() == "openrouter":
        print(f"   Using OpenRouter API with model: {OPENROUTER_MODEL}")
        analysis = analyze_text_openrouter_sync(text)
    else:
        print(f"   Using external NLP API: {NLP_API_URL}")
        analysis = analyze_text_sync(text)
    
    # Prepare result payload (AnalysisCompletedEvent)
    result = {
        "entry_id": entry_id,
        "user_id": user_id,
        "sentiment": analysis.get("sentiment", 0.0),
        "themes": analysis.get("themes", ["general"]),
        "summary": analysis.get("summary", text[:200])
    }
    
    print(f"✓ Analysis complete for entry {entry_id}")
    print(f"  Sentiment: {result['sentiment']:.2f}")
    print(f"  Themes: {', '.join(result['themes'][:5])}")
    print(f"  Summary: {result['summary'][:80]}...")
    
    # Store results in MongoDB
    print(f"💾 Storing analysis in MongoDB...")
    store_success = store_analysis_sync(entry_id, result)
    
    if not store_success:
        print(f"⚠️ Warning: Analysis completed but not stored in MongoDB")
    
    return result
