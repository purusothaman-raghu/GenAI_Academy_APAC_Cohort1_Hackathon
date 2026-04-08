from google.adk import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

# --- Configuration ---
# Update with your specific project details if needed
PROJECT_ID = "my-project-indhu-492606" 
gemini_model = "gemini-2.5-flash"

# 1. Define the Toolset
# ADK will manage the MCP connection lifecycle automatically
db_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="python",
            args=["personal_assistant/db_MCP_server.py"]
        ),
        timeout=30
    )
)

# 2. Task Manager Agent
task_agent = Agent(
    model=gemini_model,
    name="task_manager",
    description="Handles task creation, status updates, and project tracking.",
    instruction="You are an expert project manager. Help the user organize their workload.",
    tools=[db_toolset] 
)

# 3. Schedule Manager Agent
schedule_agent = Agent(
    model=gemini_model,
    name="schedule_manager",
    description="Manages calendar events, reminders, and appointments.",
    instruction="You are a scheduling assistant. Focus on time management.",
    tools=[db_toolset] 
)

# 4. Information Scout Agent
info_agent = Agent(
    model=gemini_model,
    name="info_scout",
    description="Retrieves and summarizes information.",
    instruction="You are a research specialist. Provide concise summaries."
)

# 5. Root Coordinator (Must be exposed at the global level)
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
)
