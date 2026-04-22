from langdetect import detect, DetectorFactory
DetectorFactory.seed = 0  # makes detection consistent

SUPPORTED = {"en", "hi", "ta"}

def detect_language(text: str) -> str:
    try:
        lang = detect(text)
        return lang if lang in SUPPORTED else "en"
    except:
        return "en"