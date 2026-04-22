import httpx
import time

class TTSService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.elevenlabs.io/v1"
        
        # Language-specific voice IDs (set these up in ElevenLabs)
        self.voices = {
            "en": "voice_id_english",
            "hi": "voice_id_hindi", 
            "ta": "voice_id_tamil",
        }
    
    async def synthesize(self, text: str, language: str) -> tuple[bytes, float]:
        start = time.time()
        voice_id = self.voices.get(language, self.voices["en"])
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/text-to-speech/{voice_id}/stream",
                headers={"xi-api-key": self.api_key},
                json={
                    "text": text,
                    "model_id": "eleven_turbo_v2",  # fastest model
                    "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
                }
            )
        
        latency_ms = (time.time() - start) * 1000
        return response.content, latency_ms