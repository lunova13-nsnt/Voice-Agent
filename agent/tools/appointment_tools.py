import aiosqlite
import uuid
import json
from datetime import datetime
from backend.db.database import DB_PATH

class AppointmentTools:

    async def check_availability(self, specialty: str, date: str) -> dict:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT d.id, d.name, ds.available_slots
                   FROM doctors d
                   JOIN doctor_schedule ds ON d.id = ds.doctor_id
                   WHERE LOWER(d.specialty) LIKE ? AND ds.date = ?""",
                (f"%{specialty.lower()}%", date)
            ) as cursor:
                rows = await cursor.fetchall()
                if not rows:
                    return {"available": False, "message": f"No {specialty} available on {date}"}
                results = []
                for row in rows:
                    slots = json.loads(row["available_slots"])
                    if slots:
                        results.append({
                            "doctor_id": row["id"],
                            "doctor_name": row["name"],
                            "slots": slots
                        })
                if not results:
                    return {"available": False, "message": "No open slots on that date"}
                return {"available": True, "doctors": results}

    async def book_appointment(self, patient_id: str, doctor_id: str,
                                date: str, time: str) -> dict:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row

            # Check conflict
            async with db.execute(
                """SELECT id FROM appointments
                   WHERE doctor_id=? AND date=? AND time=? AND status='confirmed'""",
                (doctor_id, date, time)
            ) as cursor:
                if await cursor.fetchone():
                    return {"success": False, "error": "Slot already booked"}

            # Check not in past
            try:
                appt_dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
                if appt_dt < datetime.now():
                    return {"success": False, "error": "Cannot book a past time slot"}
            except ValueError:
                pass

            # Create booking
            appt_id = str(uuid.uuid4())
            await db.execute(
                """INSERT INTO appointments (id, patient_id, doctor_id, date, time)
                   VALUES (?,?,?,?,?)""",
                (appt_id, patient_id, doctor_id, date, time)
            )

            # Remove slot from schedule
            async with db.execute(
                "SELECT available_slots FROM doctor_schedule WHERE doctor_id=? AND date=?",
                (doctor_id, date)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    slots = json.loads(row["available_slots"])
                    slots = [s for s in slots if s != time]
                    await db.execute(
                        "UPDATE doctor_schedule SET available_slots=? WHERE doctor_id=? AND date=?",
                        (json.dumps(slots), doctor_id, date)
                    )

            await db.commit()
            return {"success": True, "appointment_id": appt_id}

    async def cancel_appointment(self, appointment_id: str) -> dict:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE appointments SET status='cancelled' WHERE id=?",
                (appointment_id,)
            )
            await db.commit()
            return {"success": True, "message": "Appointment cancelled"}

    async def reschedule_appointment(self, appointment_id: str,
                                      new_date: str, new_time: str) -> dict:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT patient_id, doctor_id FROM appointments WHERE id=?",
                (appointment_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if not row:
                    return {"success": False, "error": "Appointment not found"}
                patient_id = row["patient_id"]
                doctor_id = row["doctor_id"]

            await db.execute(
                "UPDATE appointments SET status='rescheduled' WHERE id=?",
                (appointment_id,)
            )
            await db.commit()

        return await self.book_appointment(patient_id, doctor_id, new_date, new_time)

    async def get_patient_appointments(self, patient_id: str) -> list:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT a.id, a.date, a.time, a.status, d.name as doctor_name, d.specialty
                   FROM appointments a
                   JOIN doctors d ON a.doctor_id = d.id
                   WHERE a.patient_id=? AND a.status='confirmed'
                   ORDER BY a.date, a.time""",
                (patient_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]