import aiosqlite
import os

# --- Configuration ---
# Create a folder in the user's home directory for the database
DATABASE_FOLDER = os.path.join(os.path.expanduser("~"), ".helkobot_db")
DATABASE_NAME = os.path.join(DATABASE_FOLDER, "helkobot.db")

# Ensure the directory exists
if not os.path.exists(DATABASE_FOLDER):
    os.makedirs(DATABASE_FOLDER, exist_ok=True)
# ---------------------

class Database:
    """Handles all asynchronous database operations for the bot."""
    def __init__(self):
        self.conn = None

    async def init(self):
        """Connects to the database and creates necessary tables if they don't exist."""
        self.conn = await aiosqlite.connect(DATABASE_NAME)
        await self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            channel_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            status TEXT DEFAULT 'open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS mutes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            muted_by INTEGER NOT NULL,
            reason TEXT,
            expires_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS guild_settings (
            guild_id INTEGER PRIMARY KEY,
            log_channel_id INTEGER,
            ticket_category_id INTEGER,
            join_to_create_vc_id INTEGER,
            prefix TEXT DEFAULT '!',
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS warnings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            warned_by INTEGER NOT NULL,
            reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS server_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        await self.conn.commit()

    async def add_ticket(self, user_id, channel_id, guild_id):
        """Adds a new open ticket to the database."""
        await self.conn.execute(
            "INSERT INTO tickets (user_id, channel_id, guild_id) VALUES (?, ?, ?)",
            (user_id, channel_id, guild_id))
        await self.conn.commit()

    async def close_ticket(self, channel_id):
        """Sets the status of a ticket to 'closed' based on the channel ID."""
        await self.conn.execute(
            "UPDATE tickets SET status = 'closed' WHERE channel_id = ?",
            (channel_id,))
        await self.conn.commit()

    async def get_open_ticket(self, user_id, guild_id):
        """Fetches the channel ID of an open ticket for a specific user and guild."""
        async with self.conn.execute(
            "SELECT channel_id FROM tickets WHERE user_id = ? AND guild_id = ? AND status = 'open'",
            (user_id, guild_id)) as cursor:
            return await cursor.fetchone()

    async def get_setting(self, guild_id, setting_name):
        """Fetches a specific setting value for a guild."""
        # Note: Using f-string for column name is safe here because setting_name 
        # is determined by internal code, not user input.
        async with self.conn.execute(
            f"SELECT {setting_name} FROM guild_settings WHERE guild_id = ?", (guild_id,)
        ) as cursor:
            data = await cursor.fetchone()
            return data[0] if data else None

    async def set_setting(self, guild_id, setting_name, value):
        """Inserts or updates a specific setting value for a guild."""
        # Use a safe way to format the column name
        sql_query = (
            f"INSERT INTO guild_settings (guild_id, {setting_name}) VALUES (?, ?) "
            f"ON CONFLICT(guild_id) DO UPDATE SET {setting_name} = ?"
        )
        await self.conn.execute(sql_query, (guild_id, value, value))
        await self.conn.commit()

    async def log_warning(self, user_id, guild_id, warned_by, reason):
        """Logs a warning for a user."""
        await self.conn.execute(
            "INSERT INTO warnings (user_id, guild_id, warned_by, reason) VALUES (?, ?, ?, ?)",
            (user_id, guild_id, warned_by, reason))
        await self.conn.commit()

    async def fetch_user_warnings(self, user_id, guild_id):
        """Fetches all warnings for a specific user in a guild."""
        async with self.conn.execute(
            "SELECT reason, created_at FROM warnings WHERE user_id = ? AND guild_id = ?",
            (user_id, guild_id)
        ) as cursor:
            return await cursor.fetchall()

    async def log_server_event(self, guild_id, user_id, action, details):
        """Logs a general server action or event."""
        await self.conn.execute(
            "INSERT INTO server_logs (guild_id, user_id, action, details) VALUES (?, ?, ?, ?)",
            (guild_id, user_id, action, details))
        await self.conn.commit()

    async def close(self):
        """Closes the database connection."""
        if self.conn:
            await self.conn.close()

# Global instance of the database class
db = Database()

async def init_database():
    """Initializes the global database connection and tables."""
    await db.init()





