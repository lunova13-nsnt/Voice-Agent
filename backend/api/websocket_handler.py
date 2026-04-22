from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uuid
import json
import base64

app = FastAPI()

# Initialize all services at startup
@app.on_event("startup")
async def startup():
    # Initialize DB pool, Redis, etc.
    pass

@app.websocket("/ws/voice/{phone_number}")
async def voice_endpoint(websocket: WebSocket, phone_number: str):
    await websocket.accept()
    session_id = str(uuid.uuid4())
    
    # Load patient context
    patient = await persistent_memory.get_patient_profile(phone_number)
    if not patient:
        # New patient — create profile
        patient = {"id": str(uuid.uuid4()), "name": "Patient", "preferred_language": "en"}
    
    session_ctx = await session_memory.get_context(session_id)
    session_ctx["patient_id"] = patient["id"]
    session_ctx["language"] = patient["preferred_language"]
    
    try:
        while True:
            # Receive audio bytes from client
            data = await websocket.receive_bytes()
            
            # === Stage 1: STT ===
            import time
            stt_start = time.time()
            transcript = await stt_service.transcribe(data)
            stt_ms = (time.time() - stt_start) * 1000
            latency_logger.log(session_id, "STT", stt_ms)
            
            if not transcript:
                continue
            
            # === Stage 2: Language Detection ===
            detected_lang = detect_language(transcript)
            if detected_lang != session_ctx["language"]:
                session_ctx["language"] = detected_lang
                await persistent_memory.update_language_preference(patient["id"], detected_lang)
            
            # === Stage 3: Add to session context ===
            await session_memory.add_message(session_id, "user", transcript)
            session_ctx = await session_memory.get_context(session_id)
            
            # === Stage 4: LLM Agent ===
            patient_history = await persistent_memory.get_patient_history(patient["id"])
            
            llm_start = time.time()
            response_text, llm_ms = await agent.process(
                messages=session_ctx["messages"],
                language=session_ctx["language"],
                patient_profile=patient,
                history=patient_history,
                patient_id=patient["id"]
            )
            latency_logger.log(session_id, "LLM", llm_ms)
            
            # === Stage 5: TTS ===
            tts_start = time.time()
            audio_bytes, tts_ms = await tts_service.synthesize(
                response_text, session_ctx["language"]
            )
            latency_logger.log(session_id, "TTS", tts_ms)
            
            # === Log total ===
            latency_logger.log_total(session_id, stt_ms, llm_ms, tts_ms)
            
            # === Stage 6: Save response to session ===
            await session_memory.add_message(session_id, "assistant", response_text)
            
            # === Stage 7: Send audio back ===
            await websocket.send_json({
                "type": "audio",
                "data": base64.b64encode(audio_bytes).decode(),
                "transcript": response_text,
                "language": session_ctx["language"]
            })
    
    except WebSocketDisconnect:
        # Save session summary to persistent memory
        await persistent_memory.save_interaction_summary(
            patient["id"], session_id, 
            f"Session completed. Messages: {len(session_ctx['messages'])}"
        )
        await session_memory.clear_session(session_id)