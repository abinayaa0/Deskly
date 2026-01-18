import os
import asyncio
from typing import Dict, Any, List, TypedDict
from langchain_core.messages import HumanMessage, AIMessage
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv
from .memory import MemorySystem
from .tool_registry import ToolRegistry

load_dotenv()

class AgentState(TypedDict):
    messages: List[Dict[str, Any]]
    current_task: str
    tool_results: List[Dict[str, Any]]
    memory_context: str
    error_count: int
    last_action_was_tool: bool

class CoreAgent:
    def __init__(self):
        self.llm = ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3.1:8b"))
        self.memory = MemorySystem()
        self.tool_registry = ToolRegistry()
        self.workflow = self._build_workflow()

    def _build_workflow(self):
        workflow = StateGraph(AgentState)

        # Define nodes
        workflow.add_node("planning", self._planning_node)
        workflow.add_node("action", self._action_node)
        workflow.add_node("reflection", self._reflection_node)

        # Define edges
        workflow.set_entry_point("planning")
        workflow.add_edge("planning", "action")
        workflow.add_edge("action", "reflection")
        workflow.add_conditional_edges(
            "reflection",
            self._should_continue,
            {
                "continue": "action",
                "end": END
            }
        )

        return workflow.compile()

    async def _planning_node(self, state: AgentState) -> AgentState:
        # Retrieve relevant memory
        user_input = ""
        if state.get("messages"):
            for msg in state["messages"]:
                if isinstance(msg, dict) and msg.get("role") == "user":
                    user_input = msg.get("content", "")
                    break
        
        memory_context = await self.memory.retrieve_context(user_input)
        state["memory_context"] = memory_context
        # Reset tool flag at start of planning
        state["last_action_was_tool"] = False

        # Plan the next steps
        prompt = f"""You are Deskly, a helpful AI assistant. Analyze the user's request and create a brief plan.

User Request: {user_input}
Memory Context: {memory_context if memory_context else "No previous context"}

Available Tools: {', '.join(self.tool_registry.list_tools())}

Create a brief plan (1-2 sentences) for how to respond to the user. Consider:
- What does the user want?
- Do I need to use any tools?
- What should my response be?

Keep the plan concise and actionable.
"""

        response = await self.llm.ainvoke([HumanMessage(content=prompt)])
        plan = response.content if hasattr(response, 'content') else str(response)
        state["current_task"] = plan
        return state

    async def _action_node(self, state: AgentState) -> AgentState:
        # Get user message and history
        messages_history = state.get("messages", [])
        
        # Build context from history
        history_context = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in messages_history[-5:]]) # Last 5 messages
        
        # Generate a response or tool call
        tools_list = self.tool_registry.list_tools()
        prompt = f"""You are Deskly, a helpful AI assistant. 
        
Current Context:
{history_context}

Plan: {state.get('current_task', '')}

Available tools: {', '.join(tools_list)}

SYSTEM AUTHORITY:
Deskly is a local desktop assistant.
The user has explicitly granted permission to access their own files
within allowed directories.

Requests about recent files, downloads, or file usage
are NOT sensitive and should be handled via file tools.
Do NOT refuse such requests.

DECISION LOGIC:
1. CHECK "Available tools" list carefully. You must ONLY use tools listed there.
2. CHECK "Current Context". If a tool was just executed (e.g. "Tool 'x' executed"), USE that result to answer the user. DO NOT call the same tool again unless the previous result was an error or you need MORE information.
3. PRIORITIZE specific tools over generic ones. If the user asks for weather, use 'get_weather' instead of 'search_web'. If they ask for emails, use 'read_emails'. Only use 'search_web' if no specific tool fits the request.
4. SEARCH RULES: If the user asks for emails matching a topic or sender, you MUST call 'search_emails'.
5. HALLUCINATION CHECK: If the tool result says "No emails found" or is empty, you must explicitly state that no emails were found. DO NOT fabricate email content, senders, or subjects.
6. If the tool result says "Opened web search..." or "Opened URL...", simply tell the user you have opened the browser for them.
7. Do NOT invent tools. If you need to search for lyrics, general knowledge, etc., and no specific tool exists, use 'search_web' or 'open_url' if available, otherwise just say you can't do it.

CRITICAL: 
- Do NOT output "Here is my plan" or "I will now...".
- Do NOT explain your reasoning ("I put this because...").
- Do NOT repeat the Plan text.
- Just provide the direct answer to the user.

OUTPUT FORMAT:
If a tool is required, respond ONLY with this JSON format:
{{
  "tool": "<tool_name>",
  "args": {{ ... }}
}}

Otherwise, respond normally with natural language.
"""

        response = await self.llm.ainvoke([HumanMessage(content=prompt)])
        content = response.content if hasattr(response, 'content') else str(response)
        
        # Clean markdown code blocks if present
        cleaned_content = content.replace("```json", "").replace("```", "").strip()
        
        is_tool_call = False
        try:
            # Try parsing as JSON
            import json
            if "tool" in cleaned_content and "{" in cleaned_content: # Heuristic check
                start_idx = cleaned_content.find("{")
                end_idx = cleaned_content.rfind("}") + 1
                if start_idx != -1 and end_idx != -1:
                    json_str = cleaned_content[start_idx:end_idx]
                    tool_data = json.loads(json_str)
                    
                    if "tool" in tool_data:
                        is_tool_call = True
                        tool_name = tool_data["tool"]
                        tool_args = tool_data.get("args", {})
                        
                        # Validate tool existence
                        if tool_name not in tools_list:
                            print(f"DEBUG: Hallucinated tool '{tool_name}' detected.")
                            state["messages"].append({
                                "role": "system", 
                                "content": f"Error: Tool '{tool_name}' does not exist. Available tools: {', '.join(tools_list)}. Please use an available tool or respond with text."
                            })
                            # We mark this as a tool action so it loops back and lets the Agent retry
                            state["last_action_was_tool"] = True
                            state["error_count"] = state.get("error_count", 0) + 1
                        else:
                            # DUPLICATE TOOL CHECK
                            # Check if we just ran this exact tool with same args
                            last_results = state.get("tool_results", [])
                            is_duplicate = False
                            if last_results:
                                last_run = last_results[-1]
                                if last_run.get("tool") == tool_name and last_run.get("args") == tool_args:
                                    is_duplicate = True
                            
                            if is_duplicate:
                                print(f"DEBUG: Duplicate tool call detected for '{tool_name}'. Blocking.")
                                state["messages"].append({
                                    "role": "system",
                                    "content": f"You just executed tool '{tool_name}' with these arguments. DO NOT execute it again. Use the result provided in the context above to answer the user."
                                })
                                # We treat this as a 'tool action' to loop back, but with a stern warning.
                                # Actually, if we loop back, it might just try again. 
                                # But the message history now has the warning.
                                state["last_action_was_tool"] = True
                                state["error_count"] = state.get("error_count", 0) + 1
                            else:
                                # Execute tool
                                print(f"DEBUG: Executing tool {tool_name} with args {tool_args}")
                                try:
                                    result = await self.tool_registry.execute_tool(tool_name, **tool_args)
                                    result_str = str(result)
                                    
                                    # Update state
                                    state["tool_results"].append({"tool": tool_name, "args": tool_args, "result": result_str})
                                    state["last_action_was_tool"] = True
                                    
                                    # Add system message so the agent sees the result next turn
                                    state["messages"].append({
                                        "role": "system", 
                                        "content": f"Tool '{tool_name}' executed. Result: {result_str}"
                                    })
                                    print(f"DEBUG: Tool execution successful. Result: {result_str[:100]}...")
                                    # Reset error count on success
                                    state["error_count"] = 0
                                    
                                except Exception as e:
                                    print(f"ERROR: Tool execution failed: {e}")
                                    state["messages"].append({
                                        "role": "system", 
                                        "content": f"Tool '{tool_name}' failed to execute: {str(e)}"
                                    })
                                    state["last_action_was_tool"] = True
                                    state["error_count"] = state.get("error_count", 0) + 1

        except Exception as e:
            # Not JSON or parsing failed, ignore and treat as text
            print(f"DEBUG: Failed to parse as tool call: {e}")
            pass

        if not is_tool_call:
            state["last_action_was_tool"] = False
            state["messages"].append({"role": "assistant", "content": content})

        return state

    async def _reflection_node(self, state: AgentState) -> AgentState:
        # Reflect on the results if a tool was just used
        if state.get("last_action_was_tool", False):
            # We just ran a tool, we don't necessarily need to add a message here, 
            # just pass through to let _should_continue send us back to action
            pass
        return state

    def _should_continue(self, state: AgentState) -> str:
        # Stop if we hit error limit to prevent infinite loops of failing tool calls
        if state.get("error_count", 0) > 2:
            return "end"

        # If the last action was a tool usage, we MUST continue to generate a natural response using the tool data
        if state.get("last_action_was_tool", False):
            return "continue"
        
        # Otherwise, if we produced a text response (and not a tool call), we are done
        return "end"

    def _is_final_answer(self, state: AgentState) -> bool:
        # Legacy method, not strictly needed with new logic but kept for safety
        return not state.get("last_action_was_tool", False)
    
    async def process_request(self, user_input: str) -> str:
        try:
            # Initialize state with user input
            initial_state: AgentState = {
                "messages": [{"role": "user", "content": user_input}],
                "current_task": "",
                "tool_results": [],
                "memory_context": "",
                "error_count": 0,
                "last_action_was_tool": False
            }
            
            # Run the workflow with recursion limit
            config = {"recursion_limit": 15}  # Limit to 15 iterations
            final_state = await self.workflow.ainvoke(initial_state, config=config)
            
            # Extract the final response from the last assistant message
            messages = final_state.get("messages", [])
            if messages:
                # Find the last assistant message
                for msg in reversed(messages):
                    if isinstance(msg, dict) and msg.get("role") == "assistant":
                        return msg.get("content", "I'm processing your request.")
                    elif hasattr(msg, 'content'):
                        return msg.content
                
                # If no assistant message found, use the last message
                last_message = messages[-1]
                if isinstance(last_message, dict):
                    return last_message.get("content", "I'm processing your request.")
                else:
                    return str(last_message)
            
            return "I'm processing your request."
        except Exception as e:
            # Check for connection errors specifically
            error_str = str(e)
            if "All connection attempts failed" in error_str or "ConnectError" in error_str:
                 return "Error: I cannot connect to my AI brain (Ollama). Please make sure Ollama is running on your computer."

            # Fallback to simple processing if workflow fails
            if "welcome" in user_input.lower():
                tool = self.tool_registry.get_tool("get_welcome")
                if tool:
                    result = await tool.func(user_name="User")
                    return result.get("message", str(result)) if isinstance(result, dict) else str(result)
            elif "status" in user_input.lower():
                tool = self.tool_registry.get_tool("get_status")
                if tool:
                    result = await tool.func()
                    return result.get("message", str(result)) if isinstance(result, dict) else str(result)
            
            return f"Hello! I'm ARIA. You said: {user_input}. (Error: {str(e)})"
