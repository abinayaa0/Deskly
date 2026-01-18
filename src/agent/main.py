import sys
import asyncio
import json
import os

# Add parent directories to path to allow imports
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
sys.path.append(src_dir)
sys.path.append(os.path.join(src_dir, 'tools'))

print(f"DEBUG: Starting ARIA Main. Path: {sys.path}", flush=True)

try:
    from agent.core import CoreAgent
    print("DEBUG: CoreAgent imported", flush=True)
    from agent.tool_registry import ToolRegistry, create_tool
    print("DEBUG: ToolRegistry imported", flush=True)
except Exception as e:
    print(f"ERROR: Import failed: {e}", flush=True)
    sys.exit(1)

from tools.email_tool import EmailTool
from tools.file_tool import FileTool
from tools.browser_tool import BrowserTool
from tools.system_tool import SystemTool
from tools.welcome_tool import WelcomeTool

class ARIAMain:
    def __init__(self):
        self.agent = CoreAgent()
        # Temporarily disable voice pipeline to avoid dependency issues
        # self.voice_pipeline = VoicePipeline()
        self.tool_registry = self.agent.tool_registry

        # Register tools
        self.register_tools()

        # Set up voice pipeline callbacks
        # self.setup_voice_callbacks()

    def register_tools(self):
        # Email tool
        email_tool = EmailTool()
        self.tool_registry.register_tool(
            create_tool(
                "read_emails",
                "Read recent emails from inbox (Gmail)",
                email_tool.read_emails,
                {"num_emails": {"type": "integer", "description": "Number of emails to read (default: 5)", "required": False}}
            )
        )
        self.tool_registry.register_tool(
            create_tool(
                "send_email",
                "Send an email (Gmail)",
                email_tool.send_email,
                {
                    "to": {"type": "string", "description": "Recipient email address", "required": True},
                    "subject": {"type": "string", "description": "Email subject", "required": True},
                    "body": {"type": "string", "description": "Email body", "required": True}
                }
            )
        )
        self.tool_registry.register_tool(
            create_tool(
                "search_emails",
                "Search emails by query",
                email_tool.search_emails,
                {
                    "query": {"type": "string", "description": "Search query (e.g. 'Bank', 'from:boss', 'subject:meeting')", "required": True},
                    "max_results": {"type": "integer", "description": "Number of results (default 5)", "required": False}
                }
            )
        )

        # File tool
        file_tool = FileTool()
        self.tool_registry.register_tool(
            create_tool(
                "list_files",
                "List files in a directory",
                file_tool.list_files,
                {
                    "directory": {"type": "string", "description": "Directory path", "required": False},
                    "folder": {"type": "string", "description": "Alias for directory", "required": False},
                    "path": {"type": "string", "description": "Alias for directory", "required": False},
                    "limit": {"type": "integer", "description": "Limit number of files (e.g. 5)", "required": False},
                    "sort_by": {"type": "string", "description": "Sort order (e.g. 'recent')", "required": False}
                }
            )
        )
        self.tool_registry.register_tool(
            create_tool(
                "recent_files",
                "Get recently accessed/modified files",
                file_tool.recent_files,
                {
                    "limit": {"type": "integer", "description": "Number of recent files (default 5)", "required": False}
                }
            )
        )
        self.tool_registry.register_tool(
            create_tool(
                "read_file",
                "Read content of a file",
                file_tool.read_file,
                {"path": {"type": "string", "description": "File path", "required": True}}
            )
        )

        # Browser tool
        browser_tool = BrowserTool()
        self.tool_registry.register_tool(
            create_tool(
                "open_url",
                "Open a URL in browser",
                browser_tool.open_url,
                {"url": {"type": "string", "description": "URL to open", "required": True}}
            )
        )
        self.tool_registry.register_tool(
            create_tool(
                "search_web",
                "Search the web",
                browser_tool.search_web,
                {"query": {"type": "string", "description": "Search query", "required": True}}
            )
        )

        # System tool
        system_tool = SystemTool()
        self.tool_registry.register_tool(
            create_tool(
                "get_system_info",
                "Get system information",
                system_tool.get_system_info,
                {}
            )
        )
        self.tool_registry.register_tool(
            create_tool(
                "open_application",
                "Open an application",
                system_tool.open_application,
                {"app_name": {"type": "string", "description": "Application name", "required": False}}
            )
        )

        # Welcome tool
        welcome_tool = WelcomeTool()
        self.tool_registry.register_tool(
            create_tool(
                "get_welcome",
                "Get a welcome message from ARIA",
                welcome_tool.get_welcome,
                {"user_name": {"type": "string", "description": "User name for personalized greeting", "required": False}}
            )
        )
        self.tool_registry.register_tool(
            create_tool(
                "get_status",
                "Get ARIA system status",
                welcome_tool.get_status,
                {}
            )
        )

        # Weather tool
        from tools.weather_tool import WeatherTool
        weather_tool = WeatherTool()
        self.tool_registry.register_tool(
            create_tool(
                "get_weather",
                "Get the current weather for a city",
                weather_tool.get_weather,
                {"location": {"type": "string", "description": "City name (e.g. 'Chennai')", "required": True},
                 "units": {"type": "string", "description": "Units: 'metric' (default) or 'imperial'", "required": False}}
            )
        )

    async def handle_command_async(self, command):
        parts = command.strip().split(':', 1)
        cmd_type = parts[0]
        data = parts[1] if len(parts) > 1 else ""

        if cmd_type == "MESSAGE":
            await self.process_message(data)
        elif cmd_type == "SETTINGS":
            # Handle settings update
            try:
                settings = json.loads(data)
                # self.update_settings(settings) # No settings to update without voice for now
            except json.JSONDecodeError:
                print("ERROR:Invalid settings JSON")
                sys.stdout.flush()

    # Voice settings removal
    # def update_settings(self, settings): ...

    async def run_async(self):
        print("ARIA agent started")
        sys.stdout.flush()
        
        loop = asyncio.get_running_loop()
        
        # Windows-compatible stdin reading loop
        while True:
            try:
                # Use run_in_executor to read line without blocking the event loop
                line = await loop.run_in_executor(None, sys.stdin.readline)
                if not line:
                    break
                await self.handle_command_async(line.strip())
            except Exception as e:
                print(f"ERROR: Error in input loop: {e}")
                sys.stdout.flush()

    def run(self):
        # Entry point to start the async loop
        try:
            asyncio.run(self.run_async())
        except KeyboardInterrupt:
            print("Shutting down Deskly...")
        except Exception as e:
            print(f"Fatal error: {e}")

if __name__ == "__main__":
    if sys.platform == 'win32':
        # specific policy for Windows to avoid Event Loop Closed errors
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    aria = ARIAMain()
    aria.run()
