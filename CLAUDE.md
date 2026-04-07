# DEX Screener MCP — Claude Code Instructions

This project is a DEX Screener MCP server. It connects Claude to real-time on-chain crypto data.

## What this server does

Exposes 7 tools that hit the DEX Screener public API (no auth required):
- Token search by name, symbol, or contract address
- Trading pair data across all chains
- Trending and boosted token discovery
- New token launch tracking
- Morning brief generation
- Batch token lookup (up to 30 at once)

## Working with this codebase

- All tools are in `server.py` — single file, no submodules
- Tools use FastMCP (`@mcp.tool` decorator)
- Shared API client is `dex_get()` — use this for all DEX Screener requests, never duplicate HTTP logic
- All inputs use Pydantic BaseModel — add Field() constraints for any new parameters
- All tools return formatted markdown strings

## Adding a new tool

1. Define a Pydantic input model
2. Add `@mcp.tool(name="dex_...", annotations={...})` decorator
3. Write a docstring — this becomes the tool description Claude reads
4. Call `dex_get()` for the API request
5. Format the response as markdown and return it

## DEX Screener API base URL

```
https://api.dexscreener.com
```

Key endpoints:
- `/latest/dex/search?q={query}` — search pairs
- `/tokens/v1/{chainId}/{tokenAddress}` — token pairs
- `/latest/dex/pairs/{chainId}/{pairAddress}` — specific pair
- `/token-boosts/top/v1` — trending tokens
- `/token-profiles/latest/v1` — new token profiles

## Testing

Run the server directly to verify it starts:
```bash
python3 server.py
```
Should sit silently — that means it started. Ctrl+C to stop.

Verify imports:
```bash
python3 -c "import mcp, httpx, pydantic; print('OK')"
```
