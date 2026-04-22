import time
from deepgram import DeepgramClient, LiveTranscriptionEvents, LiveOptions

class STTService:
    def __init__(self, api_key: str):
        self.client = DeepgramClient(api_key)
    
    async def transcribe_stream(self, audio_chunk: bytes, callback):
        """Stream audio chunks, get text back fast"""
        # Deepgram streaming — fires callback with transcript + latency
        connection = self.client.listen.live.v("1")
        
        options = LiveOptions(
            model="nova-2",
            language="multi",  # auto-detect language
            smart_format=True,
            interim_results=True,
        )
        
        start = time.time()
        
        def on_transcript(self, result, **kwargs):
            transcript = result.channel.alternatives[0].transcript
            if transcript:
                latency_ms = (time.time() - start) * 1000
                callback(transcript, latency_ms)
        
        connection.on(LiveTranscriptionEvents.Transcript, on_transcript)
        await connection.start(options)
        await connection.send(audio_chunk)
        return connection