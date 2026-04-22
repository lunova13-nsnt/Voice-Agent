# tests/test_appointment_tools.py
import pytest

async def test_booking_conflict():
    # Book same slot twice, second should fail
    ...

async def test_past_time_rejection():
    # Try booking yesterday, should reject
    ...

async def test_language_detection():
    from services.language_detection.detector import detect_language
    assert detect_language("मुझे डॉक्टर से मिलना है") == "hi"
    assert detect_language("Book appointment") == "en"