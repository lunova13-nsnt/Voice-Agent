import time
from datetime import datetime

class LatencyLogger:
    def __init__(self):
        self.logs = []

    def log(self, session_id: str, stage: str, latency_ms: float):
        entry = {
            "session_id": session_id,
            "stage": stage,
            "latency_ms": round(latency_ms, 2),
            "timestamp": datetime.now().isoformat()
        }
        self.logs.append(entry)
        print(f"[LATENCY] {stage}: {latency_ms:.1f}ms")
        return entry

    def log_total(self, session_id: str, stt_ms: float, llm_ms: float, tts_ms: float):
        total = stt_ms + llm_ms + tts_ms
        print(f"[LATENCY TOTAL] STT={stt_ms:.0f}ms | LLM={llm_ms:.0f}ms | TTS={tts_ms:.0f}ms | TOTAL={total:.0f}ms | {'PASS' if total < 450 else 'FAIL'}")
        return {"stt_ms": stt_ms, "llm_ms": llm_ms, "tts_ms": tts_ms, "total_ms": total}