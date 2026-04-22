import asyncio
from datetime import datetime, timedelta

class OutboundCampaign:
    def __init__(self, db_pool, telephony_client):
        self.pool = db_pool
        self.telephony = telephony_client  # Twilio or similar
    
    async def get_tomorrows_appointments(self):
        tomorrow = (datetime.now() + timedelta(days=1)).date()
        async with self.pool.acquire() as conn:
            return await conn.fetch(
                """SELECT a.id, p.phone, p.preferred_language, 
                          d.name as doctor_name, a.time
                   FROM appointments a
                   JOIN patients p ON a.patient_id = p.id
                   JOIN doctors d ON a.doctor_id = d.id
                   WHERE a.date = $1 AND a.status = 'confirmed'""",
                tomorrow
            )
    
    async def send_reminders(self):
        appointments = await self.get_tomorrows_appointments()
        for appt in appointments:
            reminder_text = self._build_reminder(
                appt["doctor_name"], appt["time"], appt["preferred_language"]
            )
            # Initiate outbound call via Twilio
            await self.telephony.make_call(
                to=appt["phone"],
                message=reminder_text,
                session_type="outbound_reminder"
            )
    
    def _build_reminder(self, doctor_name: str, time: str, language: str) -> str:
        messages = {
            "en": f"Hello! This is a reminder about your appointment with {doctor_name} tomorrow at {time}.",
            "hi": f"नमस्ते! कल {time} बजे {doctor_name} के साथ आपकी अपॉइंटमेंट की याद दिलाना चाहते हैं।",
            "ta": f"வணக்கம்! நாளை {time} மணிக்கு {doctor_name} உடன் உங்கள் சந்திப்பு நினைவூட்டல்."
        }
        return messages.get(language, messages["en"])

# Run daily via cron or background job
async def run_daily_campaigns():
    campaign = OutboundCampaign(db_pool, telephony_client)
    await campaign.send_reminders()