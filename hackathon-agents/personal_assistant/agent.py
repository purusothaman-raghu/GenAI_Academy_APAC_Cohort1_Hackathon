import sqlite3
from google.adk import Agent
#from google.adk.models.vertex_ai import VertexAI
from google.adk.sessions import DatabaseSessionService

# --- Configuration ---
PROJECT_ID = "my-project-indhu-492606" # Use your real Project ID
DB_PATH = "assistant.db"
Session_DB = "session.db"
# SQLite connection string for ADK
DB_URL = f"sqlite+aiosqlite:///{Session_DB}"



# --- STEP 1: DATABASE DEPLOYMENT (SQLite version) ---
def deploy_database():
    print("🚀 Deploying Local SQLite Database...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Ensure tables match what the tools expect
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
    print("✅ Database ready.")

deploy_database()
# --- STEP 2: INITIALIZE CLOUD MODELS & SESSIONS ---
#gemini_model = VertexAI(model="gemini-2.0-flash", project=PROJECT_ID, location=LOCATION)
gemini_model = "gemini-2.5-flash"
#gemini_model = VertexAI(
#    model="gemini-2.5-flash",
#    project=PROJECT_ID, 
#    location=LOCATION
#    )
session_service = DatabaseSessionService(db_url=DB_URL)

# --- STEP 3: DEFINE AGENT TOOLS (DB INTERFACE) ---
def add_task_to_db(title: str, priority: str = "Medium"):
    """Adds a new task to the project tracking database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO tasks (title, priority) VALUES (?, ?)", (title, priority))
    conn.commit()
    conn.close()
    return f"Task '{title}' saved to database."

def add_event_to_db(name: str, time: str):
    """Saves a calendar event to the schedule database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO calendar (event_name, start_time) VALUES (?, ?)", (name, time))
    conn.commit()
    conn.close()
    return f"Event '{name}' scheduled for {time}."

# --- STEP 4: DEFINE THE THREE AGENTS ---

# 1. Task Manager
task_agent = Agent(
    model=gemini_model,
    name="task_manager",
    description="Handles task creation, status updates, and project tracking.",
    instruction="You are an expert project manager. Help the user organize their workload.",
    tools=[add_task_to_db]
)

# 2. Schedule Manager
schedule_agent = Agent(
    model=gemini_model,
    name="schedule_manager",
    description="Manages calendar events, reminders, and appointments.",
    instruction="You are a scheduling assistant. Focus on time management.",
    tools=[add_event_to_db]
)

# 3. Information Scout
info_agent = Agent(
    model=gemini_model,
    name="info_scout",
    description="Retrieves and summarizes information or documentation.",
    instruction="You are a research specialist. Provide concise summaries."
)

# --- STEP 5: ROOT COORDINATOR ---
root_agent = Agent(
    model=gemini_model,
    name="cloud_coordinator",
    description="Primary coordinator for all requests.",
    instruction="""
    You are the central coordinator.
    - Delegate to task_manager for to-dos.
    - Delegate to schedule_manager for calendar/timing.
    - Delegate to info_scout for research/facts.
    """,
    sub_agents=[task_agent, schedule_agent, info_agent]
    #session_service=session_service
)
