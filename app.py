import streamlit as st
import asyncio
import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage

# Load environment variables
load_dotenv()

# Set page config
st.set_page_config(page_title="Zerodha AI Portfolio Manager", layout="wide")

# Import graph builder
from backend.graph import build_graph

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Cache the graph building to avoid reconnecting MCP every rerun
# Since build_graph is async, we need a wrapper.
# Streamlit's caching with async is tricky. We'll use a singleton pattern in session state for now
# or a global resource if we want it shared (but MCP client state is per-session usually safer).

async def run_chat(user_input):
    # Rebuild graph per request to avoid asyncio loop issues with Streamlit re-runs
    # In a production app, we'd use a more complex lifecycle management.
    with st.spinner("Connecting to agents..."):
        graph, mcp_client = await build_graph()
    
    try:
        # Add user message to history
        st.session_state.messages.append(HumanMessage(content=user_input))
        
        # Run graph
        inputs = {"messages": st.session_state.messages}
        
        # Create a container for the agent's response
        with st.chat_message("assistant"):
            response_container = st.empty()
            status_container = st.status("Agent processing...", expanded=True)
            
            final_response = ""
            
            async for output in graph.astream(inputs):
                # output is a dict like {'Supervisor': {'next': 'Researcher'}} 
                # or {'Researcher': {'messages': [AIMessage(...)]}}
                
                for key, value in output.items():
                    if key == "Supervisor":
                        next_agent = value.get("next")
                        if next_agent and next_agent != "FINISH":
                            status_container.write(f"Supervisor routed to: **{next_agent}**")
                    
                    elif "messages" in value:
                        # It's a worker response
                        last_msg = value["messages"][-1]
                        agent_name = last_msg.name or key
                        content = last_msg.content
                        
                        status_container.markdown(f"**{agent_name}**: {content[:100]}...")
                        # Store intermediate messages
                        st.session_state.messages.append(last_msg)

            status_container.update(label="Complete", state="complete", expanded=False)
            
            # The final answer is usually the last message in the state
            last_msg = st.session_state.messages[-1]
            if isinstance(last_msg, AIMessage):
                final_response = last_msg.content
                response_container.markdown(final_response)
    finally:
        await mcp_client.close()


def main():
    st.title("🇮🇳 Zerodha AI Portfolio Manager")
    
    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input("Zerodha API Key", value=os.getenv("KITE_API_KEY", ""), type="password")
        api_secret = st.text_input("Zerodha API Secret", value=os.getenv("KITE_API_SECRET", ""), type="password")
        
        if api_key: os.environ["KITE_API_KEY"] = api_key
        if api_secret: os.environ["KITE_API_SECRET"] = api_secret
        
        st.info("Ensure the Kite MCP Server is built and located in `kite-mcp-server/`.")

    # Display chat history
    for msg in st.session_state.messages:
        if isinstance(msg, HumanMessage):
            with st.chat_message("user"):
                st.write(msg.content)
        elif isinstance(msg, AIMessage):
            with st.chat_message("assistant"):
                # Ideally show name if available
                if msg.name:
                    st.caption(f"From: {msg.name}")
                st.write(msg.content)

    # Chat Input
    if prompt := st.chat_input("Analyze Tata Motors..."):
        asyncio.run(run_chat(prompt))

if __name__ == "__main__":
    main()

