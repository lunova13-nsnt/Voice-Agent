from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pydantic import BaseModel
import uuid
import json
import os
import time
from dotenv import load_dotenv

load_dotenv()

from backend.db.schema import create_tables
from agent.tools.appointment_tools import AppointmentTools
from memory.session_memory.session import SessionMemory
from memory.persistent_memory.persistent import PersistentMemory
from services.language_detection.detector import detect_language
from agent.reasoning.agent import VoiceAgent
from backend.utils.latency_logger import LatencyLogger

# Global instances
appointment_tools = AppointmentTools()
session_memory = SessionMemory()
persistent_memory = PersistentMemory()
latency_logger = LatencyLogger()
voice_agent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global voice_agent
    await create_tables()
    api_key = os.getenv("GROQ_API_KEY", "")
    voice_agent = VoiceAgent(api_key, appointment_tools, latency_logger)
    print("Voice AI Agent started")
    yield

app = FastAPI(title="Voice AI Agent", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

# ─── Pydantic models ───────────────────────────────────────────
class ChatRequest(BaseModel):
    phone: str
    message: str
    session_id: str = None

class PatientCreate(BaseModel):
    name: str
    phone: str
    language: str = "en"

# ─── Health check ──────────────────────────────────────────────
@app.get("/")
def health():
    return {"status": "running", "service": "Voice AI Agent"}

# ─── Patient endpoints ─────────────────────────────────────────
@app.post("/patients")
async def create_patient(data: PatientCreate):
    existing = await persistent_memory.get_patient_by_phone(data.phone)
    if existing:
        return {"message": "Patient already exists", "patient": existing}
    patient = await persistent_memory.create_patient(data.name, data.phone, data.language)
    return {"message": "Patient created", "patient": patient}

@app.get("/patients/{phone}")
async def get_patient(phone: str):
    patient = await persistent_memory.get_patient_by_phone(phone)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    history = await persistent_memory.get_patient_history(patient["id"])
    return {"patient": patient, "history": history}

# ─── Availability endpoint ─────────────────────────────────────
@app.get("/availability")
async def check_availability(specialty: str, date: str):
    result = await appointment_tools.check_availability(specialty, date)
    return result

# ─── Text chat endpoint (simulates voice pipeline) ────────────
@app.post("/chat")
async def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())

    # Get or create patient
    patient = await persistent_memory.get_patient_by_phone(request.phone)
    if not patient:
        patient = await persistent_memory.create_patient("Patient", request.phone)

    # Detect language
    t0 = time.time()
    lang = detect_language(request.message)
    stt_ms = (time.time() - t0) * 1000  # simulated STT time

    # Update language preference if changed
    if lang != patient.get("preferred_language", "en"):
        await persistent_memory.update_language_preference(patient["id"], lang)
        patient["preferred_language"] = lang

    # Add message to session
    await session_memory.add_message(session_id, "user", request.message)
    ctx = await session_memory.get_context(session_id)

    # Get history
    history = await persistent_memory.get_patient_history(patient["id"])

    # Run agent
    llm_start = time.time()
    response_text, llm_ms = await voice_agent.process(
        messages=ctx["messages"],
        language=lang,
        patient=patient,
        history=history,
        patient_id=patient["id"]
    )
    tts_ms = 80  # simulated TTS time

    # Save response
    await session_memory.add_message(session_id, "assistant", response_text)

    # Log latency
    latency_summary = latency_logger.log_total(session_id, stt_ms, llm_ms, tts_ms)

    return {
        "session_id": session_id,
        "response": response_text,
        "language_detected": lang,
        "latency": latency_summary
    }

# ─── Appointments endpoint ─────────────────────────────────────
@app.get("/appointments/{phone}")
async def get_appointments(phone: str):
    patient = await persistent_memory.get_patient_by_phone(phone)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    appointments = await appointment_tools.get_patient_appointments(patient["id"])
    return {"appointments": appointments}

# ─── Latency logs ──────────────────────────────────────────────
@app.get("/latency-logs")
def get_latency_logs():
    return {"logs": latency_logger.logs}