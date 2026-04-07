# Dexscreener-mcp

> Connect Claude to real-time on-chain crypto data from DEX Screener.  
> No API key. No subscription. 100% free.

Built by [@BigBeni](https://github.com/bigbeni) · Part of the [100 Days AI Challenge](https://x.com/bigbeni)

---

## What is this?

This is an **MCP (Model Context Protocol) server** that gives Claude access to live DEX Screener data. Once connected, you can ask Claude about token prices, trending tokens, new launches, liquidity, buy/sell pressure — all in real time, directly from on-chain data.

No TradingView subscription needed. No API key. Just clone, install, and connect.

---

## What can Claude do with this?

```
"What's trending on DEX Screener right now?"
"Search for the BONK token and give me its current stats"
"Show me all trading pairs for this Solana contract address"
"Give me a morning brief — what just launched and what's being boosted?"
"Find the most liquid pair for this token"
"Batch check these 5 token addresses and compare them"
```

---

## Tools (7 total)

| Tool | Description |
|------|-------------|
| `dex_search_pairs` | Search by token name, symbol, or contract address |
| `dex_get_token_pairs` | All trading pairs for a token on a given chain |
| `dex_get_pair` | Specific pair data by pair address |
| `dex_get_trending_tokens` | Top boosted/trending tokens right now |
| `dex_get_latest_token_profiles` | Newest token listings on DEX Screener |
| `dex_get_multi_token_pairs` | Batch lookup up to 30 tokens at once |
| `dex_morning_brief` | Full morning brief — trending + new launches combined |

---

## Quick Install

### 1. Clone the repo

```bash
git clone https://github.com/bigbeni/dexscreener-mcp.git ~/dexscreener-mcp
cd ~/dexscreener-mcp
```

### 2. Install dependencies

```bash
pip3 install -r requirements.txt
```

### 3. Add to Claude Code

Edit `~/.claude.json` and add this inside `"mcpServers"`:

```json
"dexscreener": {
  "command": "/usr/local/bin/python3",
  "args": ["/Users/YOUR_USERNAME/dexscreener-mcp/server.py"]
}
```

Replace `YOUR_USERNAME` with your Mac username (`whoami` in terminal to check).

> **Windows/Linux:** Replace the command with your Python path (`which python3`) and update the args path accordingly.

### 4. Restart Claude Code

```bash
claude
```

Verify with `/mcp` — you should see `dexscreener` listed with 7 tools.

---

## Verify it's working

Once connected, paste this into Claude Code:

```
run dex_morning_brief
```

You should get a live brief of trending tokens and new launches pulled directly from DEX Screener.

---

## Chains supported

Works across all chains DEX Screener supports:

`solana` `ethereum` `bsc` `base` `arbitrum` `polygon` `avalanche` `optimism` and 50+ more

---

## Rate limits

DEX Screener public API: **300 requests/minute**. No authentication required.

---

## Add to Claude Desktop

Edit your Claude Desktop config:

**Mac:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "dexscreener": {
      "command": "python3",
      "args": ["/path/to/dexscreener-mcp/server.py"]
    }
  }
}
```

---

## Project structure

```
dexscreener-mcp/
├── server.py          # MCP server — all 7 tools live here
├── requirements.txt   # Python dependencies
├── CLAUDE.md          # Instructions for Claude Code users
└── README.md          # This file
```

---

## Built on

- [FastMCP](https://github.com/modelcontextprotocol/python-sdk) — MCP Python SDK by Anthropic
- [DEX Screener Public API](https://docs.dexscreener.com) — free, no auth required
- [httpx](https://www.python-httpx.org/) — async HTTP client
- [Pydantic](https://docs.pydantic.dev/) — input validation

---

## Disclaimer

Not affiliated with DEX Screener. Uses the DEX Screener public API. All data is for informational purposes only. Not financial advice. Do your own research before making any trading decisions.

---

## License

MIT — use freely, build on top of it, give credit if you can.

---

*Built during the 100 Days AI Challenge by BigBeni*
