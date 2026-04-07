import streamlit as st
import asyncio
import sqlite3
import pandas as pd
import uuid
from google.adk.runners import Runner

# Import your working agents and session from your backend file
from personal_assistant.agent import root_agent, session_service

DB_PATH = "assistant.db"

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

    # A button to manually refresh the sidebar if needed
    if st.button("🔄 Refresh Data"):
        st.rerun()

# --- MAIN CHAT AREA ---
# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display existing chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- ASYNC WRAPPER FOR ADK ---
async def get_agent_response(user_text: str) -> str:
    """Runs the ADK agent asynchronously."""
    
    # 1. Build the Runner
    runner = Runner(
        app_name="personal_assistant",
        agent=root_agent,
        session_service=session_service
    )
    
    # 2. Package the text into ADK's expected format
    from google.genai import types
    content_msg = types.Content(
        role="user", 
        parts=[types.Part(text=user_text)]
    )
    
    # We will store the agent's final words here
    final_reply = "No response generated."
    
    # 3. Loop through the event stream (Notice there is NO "response = ..." here)
    random_id = uuid.uuid4().hex[:8]
    u_id = f"user_{random_id}"
    s_id = f"sess_{random_id}"
    
    # This creates the entry in the internal database so 'Session not found' disappears
    await runner.session_service.create_session(app_name="personal_assistant",user_id=u_id, session_id=s_id)

    async for event in runner.run_async(
        user_id=u_id,
        session_id=s_id,
        new_message=content_msg
    ):
        try:
            # Capture the text block emitted by the agent as it thinks
            if hasattr(event, 'content') and event.content:
                final_reply = event.content.parts[0].text
        except Exception:
            pass # Ignore any empty thought bubbles
            
    # Return our extracted string! (Do NOT use .text here)
    return final_reply


# Chat input box
if prompt := st.chat_input("E.g., Schedule a meeting called 'Hackathon Sync' for 3 PM..."):
    
    # Show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Call agent and show response
    with st.chat_message("assistant"):
        with st.spinner("🧠 Agents are thinking and updating databases..."):
            try:
                # Run the ADK backend
                agent_reply = asyncio.run(get_agent_response(prompt))
                st.markdown(agent_reply)
                st.session_state.messages.append({"role": "assistant", "content": agent_reply})
                
                # Refresh the UI to update the sidebar database tables instantly
                st.rerun() 
            except Exception as e:
                st.error(f"Agent Error: {str(e)}")
