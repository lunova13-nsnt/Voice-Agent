import aiosqlite
import uuid
from typing import Optional
from backend.db.database import DB_PATH

class PersistentMemory:

    async def get_patient_by_phone(self, phone: str) -> Optional[dict]:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM patients WHERE phone=?", (phone,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def create_patient(self, name: str, phone: str, language: str = "en") -> dict:
        async with aiosqlite.connect(DB_PATH) as db:
            patient_id = str(uuid.uuid4())
            await db.execute(
                "INSERT INTO patients (id, name, phone, preferred_language) VALUES (?,?,?,?)",
                (patient_id, name, phone, language)
            )
            await db.commit()
            return {"id": patient_id, "name": name, "phone": phone, "preferred_language": language}

    async def get_patient_history(self, patient_id: str) -> list:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT a.date, a.time, a.status, d.name as doctor_name, d.specialty
                   FROM appointments a
                   JOIN doctors d ON a.doctor_id = d.id
                   WHERE a.patient_id=?
                   ORDER BY a.created_at DESC LIMIT 5""",
                (patient_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

    async def update_language_preference(self, patient_id: str, language: str):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE patients SET preferred_language=? WHERE id=?",
                (language, patient_id)
            )
            await db.commit()

    async def save_interaction_summary(self, patient_id: str, session_id: str, summary: str):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                """INSERT INTO interaction_history (id, patient_id, session_id, summary)
                   VALUES (?,?,?,?)""",
                (str(uuid.uuid4()), patient_id, session_id, summary)
            )
            await db.commit()