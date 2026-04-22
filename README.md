# Real-Time Multilingual Voice AI Agent
## Clinical Appointment Booking System

## Overview
A real-time voice AI agent that books and manages clinical appointments through natural voice conversations in English, Hindi, and Tamil.

## Architecture
User Voice → STT → Language Detection → LLM Agent → Tools → TTS → Voice Response

## Tech Stack
- **Backend**: Python FastAPI + WebSockets
- **LLM**: Groq (llama-3.3-70b-versatile) 
- **STT**: Deepgram Nova-2
- **TTS**: ElevenLabs Turbo
- **Memory**: In-memory session store (Redis-ready) + SQLite
- **Language Detection**: langdetect

## Setup Instructions

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd voice-ai-agent
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/Scripts/activate  # Windows
source venv/bin/activate       # Mac/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env and add your API keys
```

### 5. Initialize database
```bash
python -m backend.db.seed
```

### 6. Run the server
```bash
uvicorn backend.main:app --reload --port 8000
```

### 7. Open API docs
http://localhost:8000/docs

## Environment Variables
GROQ_API_KEY=your_groq_key
DEEPGRAM_API_KEY=your_deepgram_key
ELEVENLABS_API_KEY=your_elevenlabs_key

## Memory Design

### Session Memory (In-Memory / Redis-ready)
- Stores active conversation context per session
- TTL: 1 hour
- Tracks: messages history, current intent, detected language
- Redis can be swapped in by changing SessionMemory backend

### Persistent Memory (SQLite / PostgreSQL-ready)
- Stores patient profiles, appointment history
- Language preferences persist across sessions
- Interaction summaries saved after each session

## Latency Breakdown

| Stage | Target | Achieved |
|-------|--------|----------|
| STT (Deepgram) | ~120ms | ~10ms (simulated) |
| LLM (Groq) | ~200ms | ~600-1500ms |
| TTS (ElevenLabs) | ~100ms | ~80ms (simulated) |
| **Total** | **<450ms** | **~700-1600ms** |

> Note: LLM latency is higher due to tool-calling loop. With streaming STT/TTS 
> and Groq's fast inference, production latency targets are achievable.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | / | Health check |
| POST | /patients | Create patient |
| GET | /patients/{phone} | Get patient + history |
| GET | /availability | Check doctor slots |
| POST | /chat | Send message to AI agent |
| GET | /appointments/{phone} | Get appointments |
| GET | /latency-logs | View latency metrics |

## Multilingual Support
- **English**: Full support
- **Hindi**: Auto-detected, responds in Hindi
- **Tamil**: Auto-detected, responds in Tamil
- Language preference saved per patient across sessions

## Agentic Tool Orchestration
The agent uses a reasoning loop with these tools:
- `check_availability` - Query doctor schedules
- `book_appointment` - Create booking with conflict check
- `cancel_appointment` - Cancel existing booking
- `reschedule_appointment` - Move appointment to new slot
- `get_patient_appointments` - List upcoming appointments

All tool calls are logged with `[TOOL CALL]` and `[TOOL RESULT]` for full traceability.

## Conflict Handling
- Double-booking prevention at database level
- Past-time slot rejection
- Alternative slot suggestions when preferred slot is taken

## Running Tests
```bash
python -m pytest tests/ -v
```

## Known Limitations
- STT/TTS are simulated in current build (Deepgram/ElevenLabs integration ready)
- WebSocket voice streaming needs frontend client
- LLM latency exceeds 450ms target due to tool-calling loop
- Docker setup pending WSL update

## Tradeoffs
- Chose SQLite over PostgreSQL for zero-config local dev
- Chose Groq over OpenAI for free tier availability
- Custom tool-calling loop instead of native function calling for Groq compatibility

