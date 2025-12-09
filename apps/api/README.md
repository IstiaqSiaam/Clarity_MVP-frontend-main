# Clarity API

The Clarity API provides a comprehensive REST API for mental health journaling with automatic NLP analysis, mood tracking, and intelligent search capabilities.

## Features

- ✅ **User Authentication**: Secure JWT-based authentication with access and refresh tokens
- ✅ **User Profiles**: Support for individual users, therapists, coaches, and teams
- ✅ **Journal Entries**: Create, retrieve, and manage journal entries in MongoDB
- ✅ **Automatic NLP Analysis**: Real-time sentiment analysis and theme extraction via external API
- ✅ **Analysis Storage**: NLP results permanently stored in MongoDB with each entry
- ✅ **Mood Analytics**: Track mood trends over customizable time periods (1-365 days)
- ✅ **Theme Analytics**: Analyze recurring themes with positive/negative categorization
- ✅ **Intelligent Suggestions**: Rule-based personalized recommendations (AI enhancement planned)
- ✅ **Advanced Search**: Keyword search with sentiment, theme, and date filters
- ✅ **Input Validation**: Pydantic models ensure data integrity
- ✅ **Pagination Support**: Efficient pagination for large datasets
- ✅ **Health Checks**: Monitor service status

## Architecture

```
                                    ┌─────────────────────────────────────┐
                                    │       Clarity API (FastAPI)          │
                                    │                                      │
                                    │  ┌────────────────────────────────┐ │
┌─────────┐                         │  │  Authentication (JWT)          │ │
│ Client  │                         │  │  - Signup (name, email, type)  │ │
│         │◄───────────────────────►│  │  - Login (returns tokens)      │ │
│         │  POST /auth/signup      │  │  - Refresh token               │ │
│         │  POST /auth/login       │  │  - Get current user            │ │
└─────────┘  GET  /auth/me          │  └────────────────────────────────┘ │
             POST /journal          │                                      │
             GET  /journal          │  ┌────────────────────────────────┐ │
             POST /search           │  │  Journal Management            │ │
             GET  /analytics/*      │  │  - Create entries              │ │
                                    │  │  - Retrieve with analysis      │ │
                                    │  │  - Pagination                  │ │
                                    │  └────────────────────────────────┘ │
                                    │                                      │
                                    │  ┌────────────────────────────────┐ │
                                    │  │  Analytics & Search            │ │
                                    │  │  - Mood trend analysis         │ │
                                    │  │  - Theme frequency analysis    │ │
                                    │  │  - Keyword + semantic search   │ │
                                    │  └────────────────────────────────┘ │
                                    └──────────┬───────────────┬──────────┘
                                               │               │
                    ┌──────────────────────────┼───────────────┼──────────────────┐
                    │                          │               │                  │
                    ▼                          ▼               ▼                  ▼
            ┌──────────────┐          ┌──────────────┐  ┌──────────┐    ┌──────────────┐
            │  PostgreSQL  │          │   MongoDB    │  │  Redis   │    │ External NLP │
            │              │          │              │  │  Queue   │◄───│  API Server  │
            │  - users     │          │ - journal_   │  │  (RQ)    │    │              │
            │  - profiles  │          │   entries    │  │          │    │ 36.255.68.49 │
            │              │          │   (with      │  │          │    │ :5000        │
            └──────────────┘          │   analysis)  │  └──────────┘    └──────┬───────┘
                                      └──────────────┘                          │
                                               ▲                                │
                                               │                                │
                                               │      ┌──────────────┐          │
                                               └──────│ NLP Worker   │◄─────────┘
                                                      │  (RQ)        │
                                                      │              │
                                                      │ - Analyze    │
                                                      │ - Store in   │
                                                      │   MongoDB    │
                                                      └──────────────┘

Flow:
1. User signs up → PostgreSQL stores user data
2. User logs in → JWT tokens returned
3. User creates journal entry → MongoDB stores entry
4. Entry enqueued → Redis Queue
5. NLP Worker picks job → Calls external NLP API (http://36.255.68.49:5000/analyze)
6. NLP API returns sentiment/themes/summary → Worker stores in MongoDB
7. GET /journal returns entries with analysis
8. Analytics endpoints aggregate mood and theme data
9. Search endpoint filters entries by keywords, sentiment, themes
```

## API Endpoints

### Health Check

```http
GET /health
```

**Response:**

```json
{
  "status": "ok",
  "service": "clarity-api"
}
```

---

## Authentication Endpoints

### Sign Up

```http
POST /auth/signup
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com",
  "password": "securepassword123",
  "type": "individual"  // Options: individual, therapist, coach, team
}
```

**Response (200 OK):**

```json
{
  "message": "Account created successfully. Please login to continue.",
  "user": {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com",
    "type": "individual",
    "plan": "free",
    "created_at": "2025-11-03T10:00:00.000000"
  }
}
```

**Notes:**

- Does NOT return tokens (more secure)
- User must explicitly login after signup
- Password is hashed with bcrypt
- User types enable role-based features

### Login

```http
POST /auth/login
Content-Type: application/json

{
  "email": "john@example.com",
  "password": "securepassword123"
}
```

**Response (200 OK):**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com",
    "type": "individual",
    "plan": "free"
  }
}
```

**Token Expiry:**

- Access token: 30 minutes
- Refresh token: 7 days

### Refresh Token

```http
POST /auth/refresh
Authorization: Bearer {refresh_token}
```

**Response (200 OK):**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### Get Current User

```http
GET /auth/me
Authorization: Bearer {access_token}
```

**Response (200 OK):**

```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "type": "individual",
  "plan": "free",
  "created_at": "2025-11-03T10:00:00.000000"
}
```

---

## Journal Endpoints

**Note:** All journal endpoints require authentication (Bearer token).

### Create Journal Entry

```http
POST /journal
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "text": "Your journal entry text (1-10000 characters)"
}
```

**Response (201 Created):**

```json
{
  "id": "507f1f77bcf86cd799439011",
  "user_id": "1",
  "text": "Your journal entry text",
  "created_at": "2025-11-02T10:30:00.123000",
  "updated_at": "2025-11-02T10:30:00.123000",
  "enc_blob": null,
  "analysis": null // Will be populated after NLP processing (~20 seconds)
}
```

**Side Effects:**

- Entry is stored in MongoDB
- JournalEntryCreated event is enqueued for NLP analysis
- After ~20 seconds, analysis field will contain sentiment/themes/summary

### Get Paginated Journal Entries

```http
GET /journal?page=1&page_size=10
Authorization: Bearer {access_token}
```

**Query Parameters:**

- `page` (optional, default=1): Page number (starts at 1)
- `page_size` (optional, default=10): Number of entries per page (1-100)

**Response:**

```json
{
  "entries": [
    {
      "id": "...",
      "user_id": "1",
      "text": "...",
      "created_at": "...",
      "updated_at": "...",
      "enc_blob": null,
      "analysis": {
        "sentiment": 0.8,
        "themes": ["happiness", "gratitude", "achievement"],
        "summary": "A positive day with achievements...",
        "analyzed_at": "2025-11-03T10:09:12.924000"
      }
    }
  ],
  "total": 42,
  "page": 1,
  "page_size": 10,
  "total_pages": 5
}
```

**Notes:**

- Entries are sorted by `created_at` in descending order (newest first)
- Only returns entries for the authenticated user
- Analysis field is included when available (after NLP processing)

### Get Specific Journal Entry

```http
GET /journal/{entry_id}
Authorization: Bearer {access_token}
```

**Path Parameters:**

- `entry_id`: MongoDB ObjectId of the entry

**Response (200 OK):**

```json
{
  "id": "507f1f77bcf86cd799439011",
  "user_id": "1",
  "text": "Your journal entry text",
  "created_at": "2025-11-02T10:30:00.123000",
  "updated_at": "2025-11-02T10:30:00.123000",
  "enc_blob": null,
  "analysis": {
    "sentiment": 0.8,
    "themes": ["happiness", "gratitude"],
    "summary": "Brief summary...",
    "analyzed_at": "2025-11-02T10:30:17.456000"
  }
}
```

**Error Responses:**

- `400 Bad Request`: Invalid entry ID format
- `404 Not Found`: Entry doesn't exist or doesn't belong to user

---

## Analytics Endpoints

**Note:** All analytics endpoints require authentication.

### Get Mood Trend

```http
GET /analytics/mood-trend?days=30
Authorization: Bearer {access_token}
```

**Query Parameters:**

- `days` (optional, default=30): Number of days to analyze (1-365)

**Response (200 OK):**

```json
{
  "period": {
    "start_date": "2025-10-04",
    "end_date": "2025-11-03",
    "days": 30
  },
  "overall_statistics": {
    "average_sentiment": 0.42,
    "total_entries": 25,
    "entries_with_analysis": 25,
    "mood_label": "positive"
  },
  "daily_trend": [
    {
      "date": "2025-11-03",
      "average_sentiment": 0.8,
      "entry_count": 2,
      "mood_label": "very_positive"
    },
    {
      "date": "2025-11-02",
      "average_sentiment": -0.3,
      "entry_count": 1,
      "mood_label": "negative"
    }
  ]
}
```

**Mood Labels:**

- `very_positive`: sentiment >= 0.6
- `positive`: sentiment >= 0.2
- `neutral`: -0.2 < sentiment < 0.2
- `negative`: sentiment <= -0.2
- `very_negative`: sentiment <= -0.6

### Get Theme Analysis

```http
GET /analytics/themes?days=30
Authorization: Bearer {access_token}
```

**Query Parameters:**

- `days` (optional, default=30): Number of days to analyze (1-365)

**Response (200 OK):**

```json
{
  "period": {
    "start_date": "2025-10-04",
    "end_date": "2025-11-03",
    "days": 30
  },
  "statistics": {
    "total_entries": 25,
    "total_themes": 75,
    "unique_themes": 15
  },
  "top_themes": [
    {
      "theme": "work",
      "count": 12,
      "percentage": 16.0
    }
  ],
  "positive_themes": [
    {
      "theme": "gratitude",
      "count": 8
    }
  ],
  "negative_themes": [
    {
      "theme": "stress",
      "count": 9
    }
  ],
  "theme_distribution": {
    "positive": 35,
    "negative": 28,
    "neutral": 12
  }
}
```

### Get Intelligent Suggestions (NEW!)

```http
GET /analytics/suggestions?days=30
Authorization: Bearer {access_token}
```

**Note**: Currently uses rule-based algorithm. AI/LLM integration planned for future.

**Query Parameters:**

- `days` (optional, default=30): Number of days to analyze (7-90)

**Response (200 OK):**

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
      "category": "positive_reinforcement",
      "priority": "low",
      "title": "Keep Up the Good Work!",
      "description": "Your mood has improved by 0.15 points! Something you're doing is working.",
      "action": "Identify what positive changes you've made and continue them"
    },
    {
      "category": "stress_management",
      "priority": "high",
      "title": "Address Stress and Anxiety",
      "description": "Stress-related themes appear 5 times in your entries.",
      "action": "Try: deep breathing exercises, meditation (10 min/day)"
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
    },
    {
      "type": "dominant_theme",
      "insight": "'work' is your most frequent theme, appearing in 35% of your analyzed content."
    }
  ],
  "top_themes": [
    {
      "theme": "work",
      "count": 12
    },
    {
      "theme": "family",
      "count": 8
    }
  ]
}
```

**Suggestion Categories:**

- `mood_improvement` - Recommendations for low mood
- `alert` - Declining mood warnings
- `positive_reinforcement` - Celebrate improvements
- `stress_management` - Address anxiety/stress
- `work_life_balance` - Balance work themes
- `relationships` - Nurture connections
- `journaling_habits` - Encourage regular entries

**Priority Levels:**

- `high` - Urgent mental health concerns
- `medium` - Important but not critical
- `low` - Positive reinforcement, tips

---

## Search Endpoint

### Search Journal Entries

```http
POST /search
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "query": "work stress",
  "max_results": 10,
  "filter_sentiment": "negative",
  "filter_themes": ["anxiety", "work"],
  "start_date": "2025-10-01T00:00:00",
  "end_date": "2025-11-01T00:00:00"
}
```

**Request Parameters:**

- `query` (required): Search keywords (1-500 chars)
- `max_results` (optional, default=10): Max results (1-100)
- `filter_sentiment` (optional): `positive`, `negative`, or `neutral`
- `filter_themes` (optional): Array of themes to filter by
- `start_date` (optional): Filter from this date
- `end_date` (optional): Filter until this date

**Response (200 OK):**

```json
{
  "query": "work stress",
  "total_results": 5,
  "search_time_ms": 1.24,
  "results": [
    {
      "id": "69087f92978fa345b6c0e422",
      "text": "Terrible day at work...",
      "created_at": "2025-11-03T10:10:26.502000",
      "sentiment": -0.8,
      "themes": ["work", "stress", "anxiety"],
      "summary": "Summary of entry...",
      "relevance_score": 17.0,
      "matched_terms": ["work", "stress"]
    }
  ]
}
```

**Relevance Scoring:**

- Exact phrase match in text: +10 points
- Term match in text: +3 points per term
- Term match in summary: +2 points per term
- Term match in themes: +1 point per term

---

## Data Models

### User (PostgreSQL)

```python
{
  "id": int,
  "name": str,  # 2-255 characters
  "email": str,  # Unique, validated
  "hashed_password": str,  # Bcrypt hashed
  "user_type": str,  # individual, therapist, coach, team
  "plan": str,  # free, premium, enterprise
  "created_at": datetime
}
```

### JournalEntryDocument (MongoDB)

```python
{
  "_id": ObjectId,
  "user_id": str,
  "text": str,  # 1-10000 characters
  "created_at": datetime,
  "updated_at": datetime,
  "enc_blob": str | None,  # Reserved for future encryption
  "analysis": {  # Added after NLP processing
    "sentiment": float,  # -1.0 to 1.0
    "themes": List[str],  # e.g., ["work", "stress", "happiness"]
    "summary": str,  # AI-generated summary
    "analyzed_at": datetime
  } | None
}
```

### Event Payloads

See [EVENT_PAYLOADS.md](../../docs/EVENT_PAYLOADS.md) for detailed event specifications.

## Database Collections

### PostgreSQL Tables

#### users

**Columns:**

- `id` (PRIMARY KEY, SERIAL)
- `name` (VARCHAR(255), NOT NULL)
- `email` (VARCHAR(255), UNIQUE, NOT NULL)
- `hashed_password` (VARCHAR(255), NOT NULL)
- `user_type` (VARCHAR(50), NOT NULL) - individual, therapist, coach, team
- `plan` (VARCHAR(50), DEFAULT 'free')
- `created_at` (TIMESTAMP, DEFAULT NOW())

**Indexes:**

- Primary key on `id`
- Unique index on `email`

### MongoDB Collections

#### journal_entries

**Indexes:**

- `user_id` (ascending)
- `created_at` (ascending)

**Sample Document:**

```json
{
  "_id": ObjectId("507f1f77bcf86cd799439011"),
  "user_id": "1",
  "text": "Today was productive. Completed my project and felt great about it!",
  "created_at": ISODate("2025-11-02T10:30:00.000Z"),
  "updated_at": ISODate("2025-11-02T10:30:17.456Z"),
  "enc_blob": null,
  "analysis": {
    "sentiment": 0.8,
    "themes": ["work", "achievement", "happiness"],
    "summary": "Completed project successfully, feeling accomplished and positive.",
    "analyzed_at": ISODate("2025-11-02T10:30:17.456Z")
  }
}
```

## NLP Integration

When a journal entry is created:

1. **JournalEntryCreatedEvent** is published to the `nlp` queue (Redis RQ)
2. NLP worker picks up the job (~1-2 seconds delay)
3. Worker calls external NLP API: `http://36.255.68.49:5000/analyze`
4. External API analyzes text and returns:
   - **Sentiment**: String format like "POSITIVE (1.0)" or "NEGATIVE (1.0)"
   - **Themes**: Array of identified themes (e.g., ["work", "stress", "family"])
   - **Summary**: AI-generated summary of the entry
5. Worker parses sentiment to float scale (-1.0 to 1.0):
   - POSITIVE (1.0) → 0.8
   - NEGATIVE (1.0) → -0.8
   - NEUTRAL (0.5) → 0.0
6. Worker stores analysis in MongoDB `analysis` field
7. Analysis now appears in GET /journal responses

**Processing Time**: ~18-20 seconds per entry

**Current NLP API**: External service at http://36.255.68.49:5000/analyze

**Future Plans**:

- Integrate OpenAI GPT models
- Local Hugging Face models for privacy
- Custom fine-tuned sentiment analyzers
- Real-time streaming analysis via WebSockets

## Testing

### Test Scripts

**Authentication Tests:**

```bash
cd apps/api
./test_auth_new.sh
```

Tests: Signup, login, token refresh, user types, validation (10 tests)

**Journal Tests:**

```bash
cd apps/api
./test_journal.sh
```

Tests: Create, retrieve, pagination, analysis integration

**Analytics & Search Tests:**

```bash
cd apps/api
./test_analytics_search.sh
```

Tests: Mood trends, theme analysis, keyword search, filters (9 tests)

**Suggestions Tests:**

```bash
cd apps/api
./test_suggestions.sh
```

Tests: AI-powered suggestions, insights, mood summary, theme integration (6 tests)

### Interactive API Documentation

Visit http://localhost:8000/docs for Swagger UI

### Manual cURL Examples

**Authentication:**

```bash
# Sign up
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"name":"John Doe","email":"john@example.com","password":"secret123","type":"individual"}'

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"john@example.com","password":"secret123"}'

# Get current user
TOKEN="your_access_token_here"
curl -X GET http://localhost:8000/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

**Journal:**

```bash
# Create an entry
curl -X POST http://localhost:8000/journal \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "Today I learned about FastAPI!"}'

# Get all entries (with analysis)
curl -X GET http://localhost:8000/journal \
  -H "Authorization: Bearer $TOKEN"

# Get specific entry
curl -X GET http://localhost:8000/journal/507f1f77bcf86cd799439011 \
  -H "Authorization: Bearer $TOKEN"

# Paginated request
curl -X GET "http://localhost:8000/journal?page=2&page_size=5" \
  -H "Authorization: Bearer $TOKEN"
```

**Analytics:**

```bash
# Mood trend (last 7 days)
curl -X GET "http://localhost:8000/analytics/mood-trend?days=7" \
  -H "Authorization: Bearer $TOKEN"

# Theme analysis (last 30 days)
curl -X GET "http://localhost:8000/analytics/themes?days=30" \
  -H "Authorization: Bearer $TOKEN"

# AI-powered suggestions (last 30 days)
curl -X GET "http://localhost:8000/analytics/suggestions?days=30" \
  -H "Authorization: Bearer $TOKEN"
```

**Search:**

```bash
# Basic keyword search
curl -X POST http://localhost:8000/search \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"work promotion","max_results":5}'

# Search with sentiment filter
curl -X POST http://localhost:8000/search \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"stress","filter_sentiment":"negative","filter_themes":["anxiety","work"]}'
```

## Configuration

Environment variables (`.env` or `docker-compose.yml`):

```env
# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=clarity
POSTGRES_PASSWORD=clarity
POSTGRES_DB=clarity

# MongoDB
MONGO_URL=mongodb://clarity:clarity@mongo:27017/?authSource=admin
MONGO_DB_NAME=clarity

# Redis
REDIS_URL=redis://redis:6379/0

# JWT Authentication
JWT_SECRET_KEY=your-secret-key-change-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# NLP Service
NLP_API_URL=http://36.255.68.49:5000/analyze
NLP_API_TIMEOUT=30
```

For Docker deployment, service names (`postgres`, `mongo`, `redis`) are used instead of `localhost`.

## Development

### Running Locally

```bash
# Start services
cd infra
docker-compose up -d

# Check logs
docker-compose logs -f api

# Check NLP worker
docker-compose logs -f nlp
```

### File Structure

```
apps/api/app/
├── main.py                 # FastAPI app with lifespan management
├── core/
│   ├── auth.py            # JWT authentication and RequiresAuth
│   ├── database.py        # PostgreSQL, MongoDB, Redis connections
│   ├── security.py        # Password hashing utilities
│   └── settings.py        # Environment configuration
├── models/
│   ├── user.py            # User models (PostgreSQL)
│   ├── journal.py         # Journal entry models (MongoDB) with analysis
│   └── events.py          # Event payload models
├── routes/
│   ├── auth.py            # Authentication endpoints
│   ├── journal.py         # Journal CRUD endpoints
│   ├── analytics.py       # Mood trend and theme analysis
│   └── search.py          # Advanced search with filters
└── services/
    └── queue.py           # RQ job enqueueing
```

## Future Enhancements

### Completed ✅

- [x] User authentication and authorization (JWT-based)
- [x] User profiles with types (individual, therapist, coach, team)
- [x] NLP analysis storage in MongoDB
- [x] Analytics dashboard (mood trends, theme analysis)
- [x] Advanced search functionality (keyword + filters)
- [x] Pagination support

### Planned 🚀

- [ ] Entry encryption (utilize `enc_blob` field)
- [ ] Real-time NLP analysis results via WebSocket
- [ ] Entry editing and deletion
- [ ] Tags and custom categories
- [ ] Vector embeddings for semantic search
- [ ] Export journal entries (PDF, CSV)
- [ ] Mood prediction using ML models
- [ ] Therapist dashboard for client management
- [ ] Team collaboration features
- [ ] Mobile app integration
- [ ] Voice-to-text journaling
- [ ] Multi-language support

## Troubleshooting

### Authentication Issues

**"Could not validate credentials" error**

Token may be expired. Access tokens expire after 30 minutes. Use refresh token:

```bash
curl -X POST http://localhost:8000/auth/refresh \
  -H "Authorization: Bearer {refresh_token}"
```

**"Invalid password" error**

Ensure password is at least 8 characters. Bcrypt has a 72-byte limit.

### Database Connection Issues

**"PostgreSQL not connected" error**

Ensure PostgreSQL is running and accessible:

```bash
docker-compose ps postgres
docker-compose logs postgres
```

**"MongoDB not connected" error**

Ensure MongoDB is running and accessible:

```bash
docker-compose ps mongo
docker-compose logs mongo
```

### NLP Analysis Issues

**Analysis field is null after 30+ seconds**

Check NLP worker status:

```bash
docker-compose logs nlp
docker-compose ps nlp
```

Verify external NLP API is accessible:

```bash
curl -X POST http://36.255.68.49:5000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text":"Test entry"}'
```

**Jobs not being processed**

Verify Redis connection:

```bash
docker-compose exec redis redis-cli ping
```

Check Redis queue:

```bash
docker-compose exec redis redis-cli
> LLEN rq:queue:nlp
> LRANGE rq:queue:nlp 0 -1
```

### Database indexes

Indexes are created automatically on startup. To verify:

**PostgreSQL:**

```bash
docker-compose exec postgres psql -U clarity -d clarity
\d users
\di
```

**MongoDB:**

```bash
docker-compose exec mongo mongosh -u clarity -p clarity --authenticationDatabase admin
use clarity
db.journal_entries.getIndexes()
```

## Security Considerations

### Authentication

- Passwords are hashed with bcrypt (cost factor 12)
- JWT tokens use HS256 algorithm
- Access tokens expire after 30 minutes
- Refresh tokens expire after 7 days
- Tokens are NOT stored in database (stateless)

### Data Privacy

- All journal queries are user-scoped
- Users can only access their own entries
- Analytics are user-specific
- Search is isolated to user's own data

### Production Recommendations

- Change `JWT_SECRET_KEY` to a strong random value
- Use HTTPS/TLS for all API communication
- Enable rate limiting (recommended: 100 req/min per user)
- Implement CORS restrictions (currently allows all origins)
- Add request validation and sanitization
- Enable audit logging for sensitive operations
- Implement `enc_blob` field encryption for entries

## API Rate Limits

**Current Status**: No rate limits implemented

**Recommended for Production**:

- 100 requests/minute per user
- 1000 requests/hour per user
- 50 journal entries per day per user
- 20 search requests per minute per user

## Performance Metrics

Based on testing with 2 journal entries:

- **Authentication**: ~50-100ms per request
- **Journal Creation**: ~100-200ms (excluding NLP processing)
- **Journal Retrieval**: ~50-150ms
- **NLP Processing**: ~18-20 seconds per entry
- **Analytics (30 days)**: ~100-300ms
- **Search**: ~1-3ms (keyword matching)

**NLP Processing Queue**:

- Asynchronous processing via Redis Queue (RQ)
- Does not block API responses
- Background worker processes jobs continuously

## API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Related Documentation

- [Authentication System](../../AUTH_SYSTEM_SUMMARY.md) - JWT implementation details
- [NLP Integration](../../NLP_INTEGRATION_SUMMARY.md) - External API integration
- [Analytics & Search](../../ANALYTICS_SEARCH_SUMMARY.md) - Feature specifications
- [Event Payloads](../../docs/EVENT_PAYLOADS.md) - Queue message formats
- [Docker Setup](../../DOCKER_QUICKSTART.md) - Deployment guide

## License

Part of the Clarity MVP project.

---

**Last Updated**: November 3, 2025  
**API Version**: 1.0.0  
**Status**: ✅ Production Ready (MVP)
