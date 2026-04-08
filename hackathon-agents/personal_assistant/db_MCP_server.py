import sys
import sqlite3
from mcp.server.fastmcp import FastMCP

# --- Configuration ---
DB_PATH = "assistant.db"

# Initialize the FastMCP Server
# This automatically handles the low-level MCP protocol routing
mcp = FastMCP("Local-SQLite-Manager")

# --- DATABASE SETUP ---
def init_db():
    """Ensures the database and tables exist before tools are called."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            title TEXT, 
            priority TEXT, 
            status TEXT DEFAULT 'To Do'
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calendar (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            event_name TEXT, 
            start_time TEXT
        )
    """)
    conn.commit()
    conn.close()

# Run database setup on startup
init_db()

# --- EXPOSED MCP TOOLS ---

@mcp.tool()
def add_task_to_db(title: str, priority: str = "Medium") -> str:
    """
    Adds a new task to the project tracking database.
    
    Args:
        title: The description or name of the task to be done.
        priority: The priority level (e.g., High, Medium, Low). Defaults to Medium.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO tasks (title, priority) VALUES (?, ?)", (title, priority))
        conn.commit()
        return f"✅ Success: Task '{title}' (Priority: {priority}) saved to database."
    except sqlite3.Error as e:
        return f"❌ Database Error: {str(e)}"
    finally:
        conn.close()

@mcp.tool()
def add_event_to_db(event_name: str, start_time: str) -> str:
    """
    Saves a calendar event to the schedule database.
    
    Args:
        event_name: The name or title of the meeting/event.
        start_time: The time the event starts (e.g., '2026-04-09 14:00' or 'Tomorrow at 2 PM').
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO calendar (event_name, start_time) VALUES (?, ?)", (event_name, start_time))
        conn.commit()
        return f"✅ Success: Event '{event_name}' scheduled for {start_time}."
    except sqlite3.Error as e:
        return f"❌ Database Error: {str(e)}"
    finally:
        conn.close()

# --- EXECUTION ---
if __name__ == "__main__":
    # Route the print statement to stderr so it doesn't break the JSON-RPC stream
    print("🚀 Starting FastMCP Database Server on stdio...", file=sys.stderr)
    
    # Use .run() instead of .run_stdio()
    mcp.run()
