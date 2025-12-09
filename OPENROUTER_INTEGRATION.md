# OpenRouter Integration Guide

## Overview

Clarity now supports **OpenRouter** for AI-powered journal analysis! This provides more intelligent and nuanced sentiment analysis, theme detection, and summarization using state-of-the-art language models.

## Features

✅ **LLM-powered analysis** - Uses advanced language models for psychological insights  
✅ **Flexible model selection** - Choose from 100+ models (GPT-4, Claude, Llama, etc.)  
✅ **Free tier available** - Start with free models like Llama 3.1  
✅ **Graceful fallback** - Automatically handles errors and API failures  
✅ **Easy switching** - Toggle between OpenRouter and legacy external API

---

## Setup Instructions

### 1. Get Your OpenRouter API Key

1. Visit [https://openrouter.ai](https://openrouter.ai)
2. Sign up for a free account
3. Go to [Settings → API Keys](https://openrouter.ai/keys)
4. Create a new API key
5. Copy the key (starts with `sk-or-v1-...`)

### 2. Configure Environment Variables

Edit your `.env` file in the project root:

```bash
# Choose NLP service: "openrouter" or "external"
NLP_SERVICE=openrouter

# Your OpenRouter API key
OPENROUTER_API_KEY=sk-or-v1-your-actual-key-here

# Model to use (optional, defaults to free Llama model)
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct:free
```

### 3. Restart the NLP Service

```bash
cd infra
docker-compose restart nlp
```

That's it! Your journal entries will now be analyzed using OpenRouter.

---

## Available Models

### Free Models (Great for Testing)

- `meta-llama/llama-3.1-8b-instruct:free` - Fast, capable, **FREE**
- `google/gemini-flash-1.5:free` - Google's fast model, **FREE**
- `mistralai/mistral-7b-instruct:free` - Good quality, **FREE**

### Premium Models (Better Quality)

- `anthropic/claude-3.5-sonnet` - Best quality (~$3 per 1M tokens)
- `openai/gpt-4-turbo` - OpenAI's best (~$10 per 1M tokens)
- `google/gemini-pro-1.5` - Google's advanced model (~$2.50 per 1M tokens)

### Recommended: Start with Free

Use the free Llama model for development and testing. Upgrade to premium models in production if needed.

---

## Configuration Options

### Environment Variables

| Variable             | Default                                 | Description                                |
| -------------------- | --------------------------------------- | ------------------------------------------ |
| `NLP_SERVICE`        | `openrouter`                            | Service to use: `openrouter` or `external` |
| `OPENROUTER_API_KEY` | _(required)_                            | Your OpenRouter API key                    |
| `OPENROUTER_MODEL`   | `meta-llama/llama-3.1-8b-instruct:free` | Model to use for analysis                  |
| `NLP_API_TIMEOUT`    | `30`                                    | Timeout in seconds for API calls           |

### Switching Services

**Use OpenRouter (AI-powered):**

```bash
NLP_SERVICE=openrouter
```

**Use External Legacy API:**

```bash
NLP_SERVICE=external
```

---

## How It Works

### Request Flow

```
1. User creates journal entry
   ↓
2. API saves entry & enqueues to Redis
   ↓
3. NLP Worker picks up job
   ↓
4. Worker calls analyze_text_openrouter()
   ↓
5. OpenRouter API analyzes text with LLM
   ↓
6. Worker parses JSON response
   ↓
7. Results stored in MongoDB
   ↓
8. User sees sentiment, themes, summary
```

### Analysis Output

OpenRouter returns structured analysis:

```json
{
  "sentiment": 0.65,
  "themes": ["work", "achievement", "stress", "gratitude"],
  "summary": "User reflects on a productive work day with some stress but overall positive mood."
}
```

- **sentiment**: Float from -1.0 (very negative) to 1.0 (very positive)
- **themes**: 2-5 relevant psychological themes/topics
- **summary**: 1-2 sentence natural language summary

---

## Implementation Details

### Code Structure

**Location:** `apps/nlp_service/nlp/worker/jobs.py`

**Key Functions:**

- `analyze_text_openrouter()` - Calls OpenRouter API with LLM
- `analyze_text()` - Legacy external API (preserved)
- `analyze_journal_entry()` - Main entry point (auto-selects service)

### Prompt Engineering

The system uses carefully crafted prompts for consistent results:

**System Prompt:**

```
You are an expert psychological analyst. Analyze the given journal entry
and return a JSON response with:
1. sentiment: A float between -1.0 (very negative) and 1.0 (very positive)
2. themes: An array of 2-5 relevant themes/topics
3. summary: A brief 1-2 sentence summary of the entry

Return ONLY valid JSON, no additional text.
```

**User Prompt:**

```
Analyze this journal entry:

{text}

Return JSON with sentiment (float -1.0 to 1.0), themes (array of strings),
and summary (string).
```

### Error Handling

The system includes robust error handling:

1. **Missing API Key** → Falls back to basic analysis
2. **API Timeout** → Returns neutral sentiment with "journal" theme
3. **Invalid JSON** → Attempts to extract JSON from markdown blocks
4. **Rate Limits** → Falls back gracefully
5. **Network Errors** → Returns safe defaults

---

## Testing

### Test the Integration

Create a journal entry and check the logs:

```bash
# Watch NLP worker logs
docker-compose logs -f nlp
```

You should see:

```
📝 Analyzing journal entry: 507f1f77bcf86cd799439011
   Text preview: Today was a great day at work...
   Using OpenRouter API with model: meta-llama/llama-3.1-8b-instruct:free
✓ Analysis complete for entry 507f1f77bcf86cd799439011
  Sentiment: 0.75
  Themes: work, achievement, positive, gratitude
  Summary: User had a productive and positive work experience.
💾 Storing analysis in MongoDB...
✓ Stored analysis in MongoDB for entry 507f1f77bcf86cd799439011
```

### Manual Testing

You can test the OpenRouter integration directly:

```bash
# Enter the NLP container
docker-compose exec nlp bash

# Test analysis
python3 -c "
from nlp.worker.jobs import analyze_text_openrouter_sync
result = analyze_text_openrouter_sync('I had an amazing day!')
print(result)
"
```

---

## Cost Estimation

### Free Tier (Llama 3.1)

- **Cost:** $0.00
- **Rate Limit:** ~20 requests/minute (generous)
- **Quality:** Good for most use cases
- **Recommended for:** Development, testing, small deployments

### Premium Models

Assuming average journal entry is 200 words (~300 tokens):

| Model          | Cost per Entry | 1,000 Entries | 10,000 Entries |
| -------------- | -------------- | ------------- | -------------- |
| Llama 3.1 Free | $0.00          | $0.00         | $0.00          |
| Gemini Flash   | $0.00002       | $0.02         | $0.20          |
| Claude 3.5     | $0.001         | $1.00         | $10.00         |
| GPT-4 Turbo    | $0.003         | $3.00         | $30.00         |

**Recommendation:** Use free tier initially. Upgrade if quality improvement is worth the cost.

---

## Comparison: OpenRouter vs External API

| Feature         | OpenRouter                  | External API                        |
| --------------- | --------------------------- | ----------------------------------- |
| **Quality**     | ⭐⭐⭐⭐⭐ Excellent        | ⭐⭐⭐ Good                         |
| **Themes**      | Context-aware, nuanced      | Pattern-based, fixed                |
| **Summary**     | Natural language, detailed  | Basic truncation                    |
| **Sentiment**   | Nuanced (-1.0 to 1.0 scale) | 3-level (positive/neutral/negative) |
| **Cost**        | Free tier + paid options    | Free (but external dependency)      |
| **Speed**       | 1-3 seconds                 | <1 second                           |
| **Reliability** | 99.9% uptime (OpenRouter)   | Depends on external service         |
| **Maintenance** | Managed by OpenRouter       | Requires external server            |

---

## Troubleshooting

### "OPENROUTER_API_KEY not set" Warning

**Problem:** API key not configured  
**Solution:** Add `OPENROUTER_API_KEY=sk-or-v1-xxx` to your `.env` file and restart

### "OpenRouter API timeout"

**Problem:** Request taking too long  
**Solution:** Increase timeout: `NLP_API_TIMEOUT=60` in `.env`

### "Failed to parse LLM JSON response"

**Problem:** Model returned invalid JSON  
**Solution:** Try a different model (e.g., Claude or GPT-4 for better JSON compliance)

### High Costs

**Problem:** Premium model costs adding up  
**Solution:** Switch to free model: `OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct:free`

### Rate Limits

**Problem:** "429 Too Many Requests"  
**Solution:**

- Free tier: Wait a minute and retry
- Paid tier: Add credits at [openrouter.ai/credits](https://openrouter.ai/credits)

---

## Advanced Configuration

### Custom Model Selection

Choose any model from [OpenRouter's model list](https://openrouter.ai/models):

```bash
# Best quality (expensive)
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet

# Balanced (moderate cost)
OPENROUTER_MODEL=google/gemini-pro-1.5

# Fast and free
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct:free
```

### Temperature Tuning

Edit `apps/nlp_service/nlp/worker/jobs.py`:

```python
"temperature": 0.3,  # Lower = more consistent (0.0-1.0)
```

- **0.0-0.3**: Consistent, factual analysis (recommended)
- **0.4-0.7**: Balanced creativity and consistency
- **0.8-1.0**: More creative but less predictable

### Token Limits

Adjust max tokens for longer summaries:

```python
"max_tokens": 500  # Increase if summaries are truncated
```

---

## Migration from External API

Already using the external API? Migration is seamless:

1. **Add OpenRouter key** to `.env`
2. **Set** `NLP_SERVICE=openrouter`
3. **Restart** NLP service: `docker-compose restart nlp`
4. **Test** with a new journal entry
5. **Keep** external API as fallback (optional)

No data migration needed - existing entries remain unchanged.

---

## Best Practices

### Development

- Use free Llama model
- Set `NLP_SERVICE=openrouter`
- Monitor logs for quality

### Production

- Start with free tier
- Monitor costs in OpenRouter dashboard
- Upgrade to premium model if quality improvement justifies cost
- Set up OpenRouter alerts for budget limits

### Scaling

- Free tier: Good for <10,000 entries/month
- Paid tier: Required for >50,000 entries/month
- Consider caching common themes
- Batch process non-urgent entries

---

## Security Notes

🔒 **API Key Security:**

- Never commit `.env` file to git
- Use environment variables in production
- Rotate keys periodically
- Monitor usage in OpenRouter dashboard

🔒 **User Privacy:**

- Journal text is sent to OpenRouter for analysis
- OpenRouter doesn't train on your data (per their privacy policy)
- Data is encrypted in transit (HTTPS)
- Consider on-premise LLM for maximum privacy (future roadmap)

---

## Future Enhancements

**Roadmap:**

- [ ] Multi-language support
- [ ] Custom fine-tuned models
- [ ] Emotion detection (beyond sentiment)
- [ ] Mood forecasting
- [ ] Personalized insights
- [ ] Self-hosted LLM option (Ollama)

See `AI_INTEGRATION_ROADMAP.md` for details.

---

## Support

**OpenRouter Issues:**

- [OpenRouter Docs](https://openrouter.ai/docs)
- [OpenRouter Discord](https://discord.gg/openrouter)

**Clarity Issues:**

- Check logs: `docker-compose logs nlp`
- Review this guide
- Check environment variables

---

## Summary

✅ **Set** `OPENROUTER_API_KEY` in `.env`  
✅ **Set** `NLP_SERVICE=openrouter`  
✅ **Restart** NLP service  
✅ **Test** with a journal entry  
✅ **Monitor** logs and costs

**Free tier is perfect for getting started!** 🚀
