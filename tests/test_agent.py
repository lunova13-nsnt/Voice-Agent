import pytest
import asyncio
from services.language_detection.detector import detect_language
from agent.tools.appointment_tools import AppointmentTools

def test_language_detection_english():
    assert detect_language("Book appointment tomorrow") == "en"

def test_language_detection_hindi():
    assert detect_language("मुझे डॉक्टर से मिलना है") == "hi"

def test_language_detection_tamil():
    assert detect_language("நாளை மருத்துவரை பார்க்க வேண்டும்") == "ta"

def test_past_time_rejection():
    tools = AppointmentTools()
    result = asyncio.run(
        tools.book_appointment("patient1", "doctor1", "2020-01-01", "10:00")
    )
    assert result["success"] == False
    assert "past" in result["error"].lower()

