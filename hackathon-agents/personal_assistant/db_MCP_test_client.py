import asyncio
from mcp.client.stdio import stdio_client, get_default_environment
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters

async def run_test():
    print("🔍 Starting MCP Client Test...")

    # Define how to start the server (just like typing it in the terminal)
    server_params = StdioServerParameters(
        command="python",
        args=["db_MCP_server.py"],
        env=get_default_environment()
    )

    # Connect to the server via standard input/output
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            
            # 1. Initialize the connection
            await session.initialize()
            print("✅ Connected to FastMCP Server!")

            # 2. Test Tool Discovery
            print("\n🛠️  Fetching Available Tools...")
            tools_response = await session.list_tools()
            for tool in tools_response.tools:
                print(f"   - Found tool: {tool.name}")

            # 3. Test the Task Tool
            print("\n📝 Testing 'add_task_to_db'...")
            task_result = await session.call_tool(
                "add_task_to_db",
                arguments={"title": "Review MCP documentation", "priority": "High"}
            )
            # The result is returned as a list of content objects; we extract the text
            print(f"   Response: {task_result.content[0].text}")

            # 4. Test the Event Tool
            print("\n📅 Testing 'add_event_to_db'...")
            event_result = await session.call_tool(
                "add_event_to_db",
                arguments={"event_name": "Architecture Review", "start_time": "Tomorrow at 10:00 AM"}
            )
            print(f"   Response: {event_result.content[0].text}")

if __name__ == "__main__":
    asyncio.run(run_test())
