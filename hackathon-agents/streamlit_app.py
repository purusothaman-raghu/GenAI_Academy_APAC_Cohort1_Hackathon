import streamlit as st
import asyncio
import sqlite3
import pandas as pd
import uuid
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService 
from google.genai import types 

# Import your working agent
from personal_assistant.agent import root_agent

DB_PATH = "assistant.db" # Make sure this matches where your DB actually is
SESSION_DB_URL = "sqlite+aiosqlite:///session.db"

# --- Page Configuration ---
st.set_page_config(page_title="AI Assistant", page_icon="🤖", layout="wide")
st.title("🤖 Multi-Agent Personal Assistant")
st.caption("Powered by Google ADK & Gemini")

# --- SIDEBAR: Live Database Viewer ---
with st.sidebar:
    st.header("🗄️ Live Database")
    st.write("Watch the agents update these tables in real-time!")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        
        st.subheader("📋 Tasks (task_manager)")
        tasks_df = pd.read_sql_query("SELECT * FROM tasks", conn)
        st.dataframe(tasks_df, use_container_width=True, hide_index=True)
        
        st.subheader("📅 Calendar (schedule_manager)")
        events_df = pd.read_sql_query("SELECT * FROM calendar", conn)
        st.dataframe(events_df, use_container_width=True, hide_index=True)
        
        conn.close()
    except Exception as e:
        st.warning("Database not initialized yet or table missing.")

    if st.button("🔄 Refresh Data"):
        st.rerun()

# --- SESSION STATE (Fixes the Amnesia Bug) ---
if "messages" not in st.session_state:
    st.session_state.messages = []
    
# Lock the session IDs in memory so they don't regenerate on every Streamlit rerun
if "session_id" not in st.session_state:
    random_id = uuid.uuid4().hex[:8]
    st.session_state.session_id = f"sess_{random_id}"
    st.session_state.user_id = f"user_{random_id}"

# --- MAIN CHAT AREA ---
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- ASYNC WRAPPER FOR ADK ---
async def get_agent_response(user_text: str) -> str:
    """Runs the ADK agent asynchronously with proper session memory."""
    
    # 1. Initialize session service safely inside the function
    session_service = DatabaseSessionService(db_url=SESSION_DB_URL)
    
    runner = Runner(
        app_name="personal_assistant",
        agent=root_agent,
        session_service=session_service
    )
    
    content_msg = types.Content(
        role="user", 
        parts=[types.Part(text=user_text)]
    )
    
    # 2. Ensure the session exists in the DB so it doesn't throw a "Session Not Found" error
    try:
        await runner.session_service.get_session(
            app_name="personal_assistant", 
            session_id=st.session_state.session_id
        )
    except Exception:
        await runner.session_service.create_session(
            app_name="personal_assistant", 
            user_id=st.session_state.user_id, 
            session_id=st.session_state.session_id
        )

    final_reply = ""
    
    # 3. Stream the ADK response
    async for event in runner.run_async(
        user_id=st.session_state.user_id,
        session_id=st.session_state.session_id,
        new_message=content_msg
    ):
        try:
            if hasattr(event, 'content') and event.content:
                # Append chunks instead of overwriting to capture the full stream if chunked
                final_reply += event.content.parts[0].text
        except Exception:
            pass 
            
    return final_reply if final_reply else "I successfully executed the tool, but have no further text to display."

# --- CHAT INPUT ---
if prompt := st.chat_input("E.g., Schedule a meeting called 'Hackathon Sync' for 3 PM..."):
    
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("🧠 Agents are thinking and updating databases..."):
            try:
                agent_reply = asyncio.run(get_agent_response(prompt))
                st.markdown(agent_reply)
                st.session_state.messages.append({"role": "assistant", "content": agent_reply})
                
                # Refresh UI to instantly update the sidebar databases!
                st.rerun() 
            except Exception as e:
                st.error(f"Agent Error: {str(e)}")
