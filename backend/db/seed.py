import aiosqlite
import uuid
import json
from backend.db.database import DB_PATH
from backend.db.schema import create_tables

async def seed_data():
    await create_tables()
    
    async with aiosqlite.connect(DB_PATH) as db:
        # Add doctors
        doctors = [
            (str(uuid.uuid4()), "Dr. Sharma", "cardiologist"),
            (str(uuid.uuid4()), "Dr. Priya",  "dermatologist"),
            (str(uuid.uuid4()), "Dr. Kumar",  "general physician"),
        ]
        
        await db.executemany(
            "INSERT OR IGNORE INTO doctors (id, name, specialty) VALUES (?,?,?)",
            doctors
        )
        
        # Add schedules for each doctor
        from datetime import date, timedelta
        for i in range(7):
            future_date = (date.today() + timedelta(days=i+1)).isoformat()
            for doc_id, doc_name, _ in doctors:
                slots = json.dumps(["09:00","10:00","11:00","14:00","15:00","16:00"])
                await db.execute(
                    """INSERT OR IGNORE INTO doctor_schedule (id, doctor_id, date, available_slots)
                       VALUES (?,?,?,?)""",
                    (str(uuid.uuid4()), doc_id, future_date, slots)
                )
        
        # Add a test patient
        await db.execute(
            """INSERT OR IGNORE INTO patients (id, name, phone, preferred_language)
               VALUES (?,?,?,?)""",
            (str(uuid.uuid4()), "Test Patient", "+911234567890", "en")
        )
        
        await db.commit()
        print("Seed data inserted successfully")
        
        # Show what was created
        async with db.execute("SELECT name, specialty FROM doctors") as cursor:
            rows = await cursor.fetchall()
            print("Doctors added:")
            for row in rows:
                print(f"  - {row[0]} ({row[1]})")

if __name__ == "__main__":
    import asyncio
    asyncio.run(seed_data())