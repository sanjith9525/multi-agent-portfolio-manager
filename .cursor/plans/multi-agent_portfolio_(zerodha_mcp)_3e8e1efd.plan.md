# Multi-Agent Portfolio Manager (LangGraph + Zerodha MCP)

## 1. Architecture: MCP-Driven Agents

We will use the **Model Context Protocol (MCP)** to decouple the trading tools from the agent logic.

-   **Server**: Official **Zerodha Kite MCP Server** (handles API connection, auth, and tool definitions).
-   **Client**: Our Python application (LangGraph) acting as an MCP Host.

## 2. Benefits of MCP Approach

-   **Scalability**: New tools (e.g., a "News MCP" or "PDF Analysis MCP") can be added without rewriting agent code.
-   **Security**: Authentication is handled by the MCP server; agents just see authorized tools.
-   **Standardization**: Uses Zerodha's official tool definitions (Holdings, Positions, Orders) instead of custom wrappers.

## 3. Agent Roles (Updated for MCP)

### A. Supervisor (Orchestrator)

-   Routes tasks to specialized agents based on user intent.

### B. The Researcher (Fundamental)

-   **Tools**: `tavily-search` (Standard Web Search).

### C. The Chartist (Technical)

-   **Tools**: Fetches OHLC data via **Kite MCP** (`get_quote`, `get_historical`).
-   *Note*: The agent will post-process this data for indicators (RSI/MACD) internally or via a local "Analysis" tool.

### D. The Risk Manager & Trader

-   **Tools**: **Kite MCP** Tools (`get_holdings`, `get_positions`, `place_order`).
-   **Workflow**:

    1.  Agent calls `get_holdings` (via MCP).
    2.  Agent verifies constraints.
    3.  Agent calls `place_order` (via MCP).

## 4. Integration Logic

-   **Transport**: Use `stdio` or `sse` to communicate with the Kite MCP Server.
-   **Tool Loading**: At startup, query the MCP server for `list_tools`, convert them to LangChain `StructuredTool` format, and bind them to the agents.

## 5. Implementation Steps

1.  **Setup**: Install `mcp` python SDK, `langgraph`, `streamlit`.
2.  **MCP Server**: Configure the Kite MCP server (requires API Key/Secret).
3.  **MCP Client Wrapper**: Write a helper to bridge MCP Tools -> LangChain Tools.
4.  **Agents**: Define the graph nodes using these dynamic tools.
5.  **UI**: Streamlit interface to chat with the graph.

## 6. Tech Stack

-   **Orchestration**: LangGraph
-   **Protocol**: Model Context Protocol (MCP)
-   **Broker**: Zerodha Kite (via MCP Server)
-   **Frontend**: Streamlit