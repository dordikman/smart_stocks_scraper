# Financial RAG + MCP System

A financial analysis system that scrapes market data and insights, stores them in a database and vector store, and exposes them via an MCP (Model Context Protocol) server for LLM agents.

## High-Level Architecture

1.  **Scraper Layer**: Async Python scrapers to fetch strong stocks and investment insights.
2.  **Storage Layer**:
    *   **PostgreSQL**: For structured data (prices, fundamentals, articles).
    *   **Vector Store (ChromaDB)**: For embedding-based retrieval of articles.
    *   **Local JSONL**: For raw backup.
3.  **RAG Service**: Semantic search + SQL retrieval.
4.  **MCP Server**: Exposes high-level tools (`get_strong_stocks`, `compare_stocks`) to LLMs.

## Phase 5: MCP Server (Current)

In this final phase, we implemented the **MCP Server** which exposes the system's capabilities to AI agents (like Claude or custom LLM implementations) using the Model Context Protocol over stdio.

### Available Tools

The server exposes the following tools:

*   `ping`: Health check.
*   `get_strong_stocks`: Lists stocks with high article mention counts (signals).
*   `get_investment_insights`: Performs semantic RAG search over indexed articles.
*   `compare_stocks`: Compares metrics (price change, volume, mentions) for a list of tickers.

*Disclaimer: All tools are read-only and for informational purposes only.*

### Usage

#### 1. Start the Server
You can run the server directly. It listens on `stdin` and writes to `stdout` using JSON-RPC 2.0.

```bash
python -m fin_rag_agent.mcp.server
```

#### 2. Connecting an Agent
Configure your MCP client (e.g., Cursor, Claude Desktop, or a custom script) to spawn this process.

**Example Configuration (Claude Desktop / generic MCP config):**
```json
{
  "mcpServers": {
    "fin_rag_agent": {
      "command": "python",
      "args": ["-m", "fin_rag_agent.mcp.server"],
      "env": {
        "DATABASE_URL": "postgresql+psycopg2://...",
        "EMBEDDING_API_KEY": "sk-..."
      }
    }
  }
}
```

### Full Workflow Recap

1.  **Scrape Data**: `python -m fin_rag_agent.scripts.run_scrapers`
2.  **Index RAG**: `python -m fin_rag_agent.scripts.rag_tools index`
3.  **Run Server**: `python -m fin_rag_agent.mcp.server`

### Testing
Run all unit tests, including the new tool logic tests:
```bash
python -m pytest
```
