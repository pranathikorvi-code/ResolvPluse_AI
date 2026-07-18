# ResolvPulse AI — Localized Microservice Architecture

ResolvPulse AI is configured to run fully localized without external cloud service dependencies (Firebase, Supabase, or Gemini). Real integrations can be toggled by swapping out only the service adapters.

---

## 🏗️ Service Architecture Map

```
                +-----------------------------------------+
                |           Next.js 16 Client             |
                +-----------------------------------------+
                                     |
                         apiClient   |   JWT / Auth Facade
                         (api.ts)    v   (firebase.ts Redirect)
                +-----------------------------------------+
                |            FastAPI API Layer             |
                |               (main.py)                 |
                +-----------------------------------------+
                   /                 |                 \
                  /                  |                  \
  +---------------v-+       +--------v--------+       +-v---------------+
  |   Auth Engine   |       |   Storage.py    |       |   AI Engine     |
  |    (auth.py)    |       | (Local Storage) |       | (ai_service.py) |
  +-----------------+       +-----------------+       +-----------------+
    (Local Hashing)                  |                 (Mock AI Signals)
           |                         v                         |
           |                  [backend/uploads]                |
  +--------v--------+                                          |
  |   Database.py   |                                          |
  |  (Local SQLite) |<─────────────────────────────────────────+
  +─────────────────+         (Stores JSON Analysis)
   [resolvpulse.db]
```

---

## 🔌 Swapping to Production Integrations

### 1. Database (Supabase / Postgres)
The repository uses SQLite via `aiosqlite`.
To move to Supabase or PostgreSQL, open `backend/database.py` and replace the context manager connection yield:

```python
# backend/database.py
import asyncpg
from contextlib import asynccontextmanager

@asynccontextmanager
async def get_db():
    # Replace SQLite connection with PostgreSQL pool connection
    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
    try:
        yield conn
    finally:
        await conn.close()
```

### 2. AI Engine (Gemini 2.5 Flash)
The backend uses a local, text-aware entity and heuristic signal parser `MockAIService` in `backend/ai_service.py` to support instant, offline document analysis.
To replace this with real Gemini:

1. Create a `GeminiAIService` class inside `backend/ai_service.py`.
2. Configure it with `google-generativeai` client.
3. Update `get_ai_service()` call:

```python
# backend/ai_service.py
class GeminiAIService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        # Initialize Google GenAI configuration here...
        
    def analyze(self, text: str) -> dict:
        # Prompt Gemini with JSON schema instructions
        # Return validated dict response
        pass

def get_ai_service():
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return GeminiAIService(api_key)
    return MockAIService()
```

### 3. File Storage (AWS S3 or Supabase Storage)
The model abstracts uploads into `backend/storage.py`.
To switch from local drive space to AWS S3 or Supabase Storage buckets, create an alternative class and return it from the factory method:

```python
# backend/storage.py
class S3StorageService:
    def __init__(self, bucket_name: str):
        self.bucket = bucket_name
        self.s3 = boto3.client('s3')

    def save_file(self, file_bytes: bytes, filename: str) -> tuple[str, str]:
        file_id = str(uuid.uuid4())
        # upload bytes to S3 bucket...
        return file_id, f"s3://{self.bucket}/{file_id}_{filename}"

def get_storage_service():
    if os.getenv("S3_BUCKET"):
        return S3StorageService(os.getenv("S3_BUCKET"))
    return LocalStorageService()
```

### 4. User Identity (Firebase Auth)
The frontend maps authentication state to `frontend/lib/firebase.ts`. The implementation acts as a facade redirecting queries to our local registration server.
To reactivate Firebase Auth:

1. Restore real Firebase Initialisation in `frontend/lib/firebase.ts`.
2. Revert the authentication wrapper methods (e.g. `signInWithEmailAndPassword`, `createUserWithEmailAndPassword`).
3. Re-enable Firebase ID token fetching in `frontend/lib/api.ts` so the token header points back to Firebase Auth.

---

## 🏃 Running the Environment

### Prerequisites
- Python 3.12+ (tested up to 3.13.3)
- Node.js 18+

### Step 1: Install Python dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Boot Backend
```bash
python main.py
```
*App operates on `http://localhost:8000`. On first load, SQLite database will compile `resolvpulse.db` and seed demo user `demo@resolvpulse.ai` with password `Demo@123`.*

### Step 3: Install Frontend NPM packages
```bash
cd ../frontend
npm install
```

### Step 4: Boot Frontend
```bash
npm run dev
```
*Next.js 16 live on `http://localhost:3000`.*
