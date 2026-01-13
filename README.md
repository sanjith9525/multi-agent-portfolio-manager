# 🇮🇳 Zerodha AI Portfolio Manager

A multi-agent AI system for managing your Zerodha trading portfolio using natural language. Built with LangGraph, Streamlit, and a custom MCP (Model Context Protocol) server for the Kite Connect API.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Go](https://img.shields.io/badge/Go-1.21+-00ADD8.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            FRONTEND (Streamlit)                              │
│                              Chat Interface                                  │
└──────────────────────────────────┬──────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼──────────────────────────────────────────┐
│                         BACKEND (Python/LangGraph)                           │
│                                                                              │
│    ┌──────────────────────────────────────────────────────────────────┐     │
│    │                    MULTI-AGENT SUPERVISOR                         │     │
│    │                                                                   │     │
│    │   ┌────────────┐    ┌────────────┐    ┌────────────┐            │     │
│    │   │ Researcher │    │  Chartist  │    │   Trader   │            │     │
│    │   │  (Tavily)  │    │(Market Data│    │ (Trading)  │            │     │
│    │   └────────────┘    └────────────┘    └────────────┘            │     │
│    └──────────────────────────────────────────────────────────────────┘     │
│                                                                              │
│    ┌──────────────────────────────────────────────────────────────────┐     │
│    │                      MCP Client (STDIO)                           │     │
│    └──────────────────────────────────────────────────────────────────┘     │
└──────────────────────────────────┬──────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼──────────────────────────────────────────┐
│                         KITE MCP SERVER (Go)                                 │
│                                                                              │
│    21 Tools: login, get_quotes, place_order, get_holdings, etc.             │
│                           ↓                                                  │
│                  Zerodha Kite Connect API                                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

## ✨ Features

### Multi-Agent System
- **Supervisor Agent**: Routes queries to the appropriate specialist agent
- **Researcher Agent**: Uses Tavily search for news, company research, and market analysis
- **Chartist Agent**: Fetches market data, quotes, historical prices, and OHLC data
- **Trader Agent**: Manages orders, holdings, positions, and portfolio operations

### Kite MCP Server Tools
| Category | Tools |
|----------|-------|
| **Authentication** | `login` |
| **Portfolio** | `get_profile`, `get_margins`, `get_holdings`, `get_positions` |
| **Orders** | `get_orders`, `get_order_history`, `get_order_trades`, `place_order`, `modify_order`, `cancel_order` |
| **GTT Orders** | `get_gtts`, `place_gtt_order`, `modify_gtt_order`, `delete_gtt_order` |
| **Market Data** | `get_quotes`, `get_ltp`, `get_ohlc`, `get_historical_data`, `search_instruments` |
| **Mutual Funds** | `get_mf_holdings` |
| **Trades** | `get_trades` |

## 📋 Prerequisites

- Python 3.11+
- Go 1.21+
- Zerodha Kite Connect account with API access
- OpenAI API key
- Tavily API key (for research agent)

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/portfolio-management.git
cd portfolio-management
```

### 2. Set Up Environment Variables

```bash
cp env.example .env
```

Edit `.env` with your credentials:

```env
# OpenAI
OPENAI_API_KEY=your_openai_api_key

# Tavily (for Researcher agent)
TAVILY_API_KEY=your_tavily_api_key

# Zerodha Kite Connect
KITE_API_KEY=your_kite_api_key
KITE_API_SECRET=your_kite_api_secret
```

### 3. Build the Kite MCP Server

```bash
cd kite-mcp-server
go build -o kite-mcp-server .
cd ..
```

Or using Just (if available):

```bash
cd kite-mcp-server
just build
cd ..
```

### 4. Set Up Python Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 5. Run the Application

```bash
streamlit run app.py
```

Open your browser to `http://localhost:8501`

## 💬 Usage Examples

Once the app is running, try these queries:

```
"What are my current holdings?"

"Show me the price of RELIANCE and INFY"

"What's the latest news about Tata Motors?"

"Buy 10 shares of SBIN at market price"

"Show my portfolio positions and P&L"

"Get historical data for NIFTY 50 for the last month"
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for GPT-4 | Yes |
| `TAVILY_API_KEY` | Tavily API key for web search | Yes |
| `KITE_API_KEY` | Zerodha Kite API key | Yes |
| `KITE_API_SECRET` | Zerodha Kite API secret | Yes |

### MCP Server Configuration

The Kite MCP Server supports additional environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_MODE` | Server mode: `stdio`, `sse`, `http`, `hybrid` | `http` |
| `APP_PORT` | HTTP server port | `8080` |
| `APP_HOST` | HTTP server host | `localhost` |
| `LOG_LEVEL` | Logging level: `debug`, `info`, `warn`, `error` | `info` |
| `EXCLUDED_TOOLS` | Comma-separated list of tools to disable | - |

## 📁 Project Structure

```
portfolio-management/
├── app.py                  # Streamlit frontend
├── backend/
│   ├── graph.py            # LangGraph multi-agent orchestration
│   └── mcp_client.py       # MCP client for Kite server
├── kite-mcp-server/        # Go-based MCP server
│   ├── main.go             # Server entry point
│   ├── app/
│   │   └── app.go          # Application core
│   ├── kc/
│   │   ├── manager.go      # Kite Connect session management
│   │   ├── session.go      # MCP session registry
│   │   └── instruments/    # Instrument search/management
│   └── mcp/
│       ├── mcp.go          # Tool registration
│       ├── common.go       # Shared utilities
│       ├── get_tools.go    # Read-only tools
│       ├── post_tools.go   # Trading tools
│       ├── market_tools.go # Market data tools
│       └── setup_tools.go  # Authentication tools
├── requirements.txt        # Python dependencies
├── env.example             # Example environment file
└── README.md               # This file
```

## 🔒 Security Considerations

> ⚠️ **WARNING**: This system can execute real trades on your Zerodha account. Use with caution.

- **AI systems are non-deterministic** - Always verify orders before confirming
- **Never share API credentials** - Keep your `.env` file secure
- **Use read-only mode for testing** - Set `EXCLUDED_TOOLS=place_order,modify_order,cancel_order,place_gtt_order,modify_gtt_order,delete_gtt_order`
- **Monitor your account** - Check Zerodha console for unexpected activity

## 🛠️ Development

### Running Tests

```bash
# Go tests
cd kite-mcp-server
go test ./...

# With coverage
go test -cover ./...
```

### Building for Production

```bash
cd kite-mcp-server
just build-version v1.0.0
```

### Running MCP Server Standalone

```bash
# HTTP mode (for development)
APP_MODE=http ./kite-mcp-server

# STDIO mode (for integration)
APP_MODE=stdio ./kite-mcp-server
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Zerodha Kite Connect](https://kite.trade/) - Trading API
- [LangGraph](https://github.com/langchain-ai/langgraph) - Multi-agent orchestration
- [MCP-Go](https://github.com/mark3labs/mcp-go) - Model Context Protocol implementation
- [Streamlit](https://streamlit.io/) - Frontend framework
- [Tavily](https://tavily.com/) - AI search API

---

**Disclaimer**: This software is for educational purposes. Trading involves risk. The authors are not responsible for any financial losses incurred through the use of this software.

