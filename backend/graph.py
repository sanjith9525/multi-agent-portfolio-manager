import operator
import os
from typing import Annotated, List, Sequence, Tuple, Union, Any, Dict
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, FunctionMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import StructuredTool
from langchain_openai import ChatOpenAI
from langchain_community.tools.tavily_search import TavilySearchResults

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent

from backend.mcp_client import MCPToolManager, get_kite_mcp_path

# --- State Definition ---
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    next: str

# --- Supervisor ---
def create_supervisor(llm: ChatOpenAI, members: List[str]):
    system_prompt = (
        "You are a supervisor tasked with managing a conversation between the"
        " following workers: {members}. Given the following user request,"
        " respond with the worker to act next. Each worker will perform a"
        " task and respond with their results and status. When finished,"
        " respond with FINISH."
    )
    options = ["FINISH"] + members
    
    # We want the supervisor to output a JSON or a specific string mapping to the next node.
    # Function calling is good for this.
    function_def = {
        "name": "route",
        "description": "Select the next role.",
        "parameters": {
            "title": "routeSchema",
            "type": "object",
            "properties": {
                "next": {
                    "title": "Next",
                    "anyOf": [
                        {"enum": options},
                    ],
                }
            },
            "required": ["next"],
        },
    }
    
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="messages"),
            (
                "system",
                "Given the conversation above, who should act next?"
                " Or should we FINISH? Select one of: {options}",
            ),
        ]
    ).partial(options=str(options), members=", ".join(members))

    return (
        prompt
        | llm.bind_functions(functions=[function_def], function_call="route")
        | (lambda x: x.additional_kwargs["function_call"]["arguments"])
        # We'll parse the JSON in the node
    )

# --- Graph Factory ---
async def build_graph():
    """
    Builds the Multi-Agent Portfolio Graph.
    Returns: (graph_runnable, mcp_client)
    """
    # 1. Setup MCP Client
    # Ensure env vars are loaded (Streamlit will handle this, or python-dotenv)
    # For the MCP server, we need KITE_API_KEY/SECRET.
    # We pass current env to the subprocess.
    mcp_path = get_kite_mcp_path()
    mcp_client = MCPToolManager(mcp_path)
    try:
        await mcp_client.connect()
        kite_tools = await mcp_client.list_tools()
    except Exception as e:
        print(f"Failed to connect to MCP Server: {e}")
        # Fallback for testing without server
        kite_tools = []

    # 2. Categorize Tools
    # Market Data: quotes, ohlc, historical
    market_keywords = ["quote", "ohlc", "historical", "search", "ltp"]
    chartist_tools = [t for t in kite_tools if any(k in t.name for k in market_keywords)]
    
    # Trading/Risk: holdings, positions, orders, margins, profile
    # Exclude destructive ones for safety if desired, but we want full capability here.
    trading_keywords = ["holding", "position", "order", "margin", "profile", "trade"]
    trader_tools = [t for t in kite_tools if any(k in t.name for k in trading_keywords)]
    
    # Researcher Tools
    tavily_tool = TavilySearchResults(max_results=3)
    researcher_tools = [tavily_tool]

    # 3. Create Agents
    llm = ChatOpenAI(model="gpt-4-turbo-preview")

    # Helper to create an agent node
    def agent_node(agent, name):
        async def _node(state):
            result = await agent.ainvoke(state)
            # The result from create_react_agent is a dict with 'messages'
            # We want to return a message that identifies the sender
            last_message = result["messages"][-1]
            return {
                "messages": [
                    AIMessage(content=last_message.content, name=name)
                ]
            }
        return _node

    # Researcher
    research_agent = create_react_agent(llm, researcher_tools)
    research_node = agent_node(research_agent, "Researcher")

    # Chartist
    chartist_agent = create_react_agent(llm, chartist_tools)
    chartist_node = agent_node(chartist_agent, "Chartist")

    # Trader
    trader_agent = create_react_agent(llm, trader_tools)
    trader_node = agent_node(trader_agent, "Trader")

    # Supervisor
    members = ["Researcher", "Chartist", "Trader"]
    supervisor_chain = create_supervisor(llm, members)
    
    import json
    async def supervisor_node(state):
        result = await supervisor_chain.ainvoke(state)
        # result is a JSON string
        try:
            route = json.loads(result)
            return {"next": route["next"]}
        except:
            return {"next": "FINISH"}

    # 4. Build State Graph
    workflow = StateGraph(AgentState)
    
    workflow.add_node("Supervisor", supervisor_node)
    workflow.add_node("Researcher", research_node)
    workflow.add_node("Chartist", chartist_node)
    workflow.add_node("Trader", trader_node)

    # Edges
    for member in members:
        workflow.add_edge(member, "Supervisor")

    workflow.add_conditional_edges(
        "Supervisor",
        lambda x: x["next"],
        {
            "Researcher": "Researcher",
            "Chartist": "Chartist",
            "Trader": "Trader",
            "FINISH": END
        }
    )

    workflow.set_entry_point("Supervisor")
    
    graph = workflow.compile()
    return graph, mcp_client

