import json
import time
from groq import AsyncGroq
from backend.utils.latency_logger import LatencyLogger

def build_system_prompt(language: str, patient: dict, history: list) -> str:
    lang_map = {
        "en": "Respond in English.",
        "hi": "हिंदी में जवाब दें।",
        "ta": "தமிழில் பதில் அளிக்கவும்."
    }
    history_text = "\n".join([
        f"- {h['date']} {h['time']}: {h['doctor_name']} ({h['status']})"
        for h in history
    ]) or "No previous appointments"

    return f"""You are a healthcare appointment booking assistant for a voice system.

{lang_map.get(language, 'Respond in English.')}

Patient: {patient.get('name', 'Patient')}
Today: {__import__('datetime').date.today().isoformat()}

Past appointments:
{history_text}

Rules:
- Always confirm details before booking
- If slot is taken, suggest alternatives
- Keep responses SHORT (1-2 sentences max, this is voice)
- Never invent available slots, always check with tools first
- If intent is unclear, ask one clarifying question

Available tools you can call:
- check_availability(specialty, date): Check open slots
- book_appointment(doctor_id, date, time): Book a slot
- cancel_appointment(appointment_id): Cancel booking
- reschedule_appointment(appointment_id, new_date, new_time): Reschedule
- get_patient_appointments(): Get patient's appointments

When you need to call a tool, respond ONLY with this exact JSON format:
{{"tool": "tool_name", "args": {{"arg1": "value1"}}}}

When you have the final answer, respond normally in plain text.
"""

class VoiceAgent:
    def __init__(self, api_key: str, appointment_tools, latency_logger: LatencyLogger):
        self.client = AsyncGroq(api_key=api_key)
        self.tools = appointment_tools
        self.logger = latency_logger

    async def process(self, messages: list, language: str,
                      patient: dict, history: list, patient_id: str) -> tuple[str, float]:
        start = time.time()
        system_prompt = build_system_prompt(language, patient, history)
        full_messages = [{"role": "system", "content": system_prompt}] + messages

        # Agentic loop - max 5 iterations
        for _ in range(5):
            response = await self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=full_messages,
                max_tokens=300,
                temperature=0.1
            )
            reply = response.choices[0].message.content.strip()

            # Check if model wants to call a tool
            tool_call = self._parse_tool_call(reply)
            if tool_call:
                tool_name = tool_call.get("tool")
                args = tool_call.get("args", {})
                print(f"[TOOL CALL] {tool_name}({args})")

                result = await self._run_tool(tool_name, args, patient_id)
                print(f"[TOOL RESULT] {result}")

                # Add tool interaction to messages
                full_messages.append({"role": "assistant", "content": reply})
                full_messages.append({
                    "role": "user",
                    "content": f"Tool result for {tool_name}: {json.dumps(result)}"
                })
            else:
                # Final response
                latency_ms = (time.time() - start) * 1000
                return reply, latency_ms

        latency_ms = (time.time() - start) * 1000
        return "I'm sorry, I couldn't complete that request. Please try again.", latency_ms

    def _parse_tool_call(self, text: str):
        """Try to parse a tool call JSON from the model response"""
        text = text.strip()
        # Look for JSON with "tool" key
        if '{"tool":' in text or "{'tool':" in text:
            try:
                # Find JSON block
                start = text.find('{')
                end = text.rfind('}') + 1
                json_str = text[start:end]
                parsed = json.loads(json_str)
                if "tool" in parsed:
                    return parsed
            except:
                pass
        return None

    async def _run_tool(self, name: str, args: dict, patient_id: str) -> dict:
        if name == "check_availability":
            return await self.tools.check_availability(args["specialty"], args["date"])
        elif name == "book_appointment":
            return await self.tools.book_appointment(
                patient_id, args["doctor_id"], args["date"], args["time"])
        elif name == "cancel_appointment":
            return await self.tools.cancel_appointment(args["appointment_id"])
        elif name == "reschedule_appointment":
            return await self.tools.reschedule_appointment(
                args["appointment_id"], args["new_date"], args["new_time"])
        elif name == "get_patient_appointments":
            return await self.tools.get_patient_appointments(patient_id)
        return {"error": "Unknown tool"}