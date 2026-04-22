import aiosqlite
import os

DB_PATH = "voiceagent.db"

async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db