"""
DEX Screener MCP Server
-----------------------
Connect Claude to real-time on-chain crypto data from DEX Screener.
No API key required. Free public API.

Built for: OpenClaw / Claude Code / Claude Desktop
Author: BigBeni (PMC)
"""

import json
import httpx
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict
from mcp.server.fastmcp import FastMCP

# ─────────────────────────────────────────────
# Server Init
# ─────────────────────────────────────────────
mcp = FastMCP("dexscreener_mcp")

BASE_URL = "https://api.dexscreener.com"
RATE_LIMIT_NOTE = "DEX Screener allows up to 300 requests/min on the free public API."

# ─────────────────────────────────────────────
# Shared API Client
# ─────────────────────────────────────────────
async def dex_get(path: str) -> dict:
    """Make a GET request to the DEX Screener API."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(f"{BASE_URL}{path}")
        response.raise_for_status()
        return response.json()

def handle_error(e: Exception) -> str:
    """Format errors into clear, actionable messages."""
    if isinstance(e, httpx.HTTPStatusError):
        if e.response.status_code == 404:
            return "Error: Token or pair not found. Double-check the contract address or chain ID."
        elif e.response.status_code == 429:
            return f"Error: Rate limit hit. {RATE_LIMIT_NOTE}"
        return f"Error: DEX Screener API returned status {e.response.status_code}"
    elif isinstance(e, httpx.TimeoutException):
        return "Error: Request timed out. DEX Screener may be slow. Try again."
    return f"Error: {type(e).__name__}: {str(e)}"

def fmt_price(val) -> str:
    if val is None:
        return "N/A"
    try:
        f = float(val)
        if f < 0.0001:
            return f"${f:.8f}"
        elif f < 1:
            return f"${f:.6f}"
        return f"${f:,.4f}"
    except Exception:
        return str(val)

def fmt_number(val) -> str:
    if val is None:
        return "N/A"
    try:
        return f"{float(val):,.2f}"
    except Exception:
        return str(val)

def format_pair(pair: dict) -> str:
    """Format a trading pair into a clean, readable summary."""
    base = pair.get("baseToken", {})
    quote = pair.get("quoteToken", {})
    price_usd = fmt_price(pair.get("priceUsd"))
    price_native = pair.get("priceNative", "N/A")

    volume = pair.get("volume", {})
    price_change = pair.get("priceChange", {})
    liquidity = pair.get("liquidity", {})
    txns = pair.get("txns", {}).get("h24", {})

    lines = [
        f"### {base.get('name', '?')} ({base.get('symbol', '?')}) / {quote.get('symbol', '?')}",
        f"**Chain:** {pair.get('chainId', '?').upper()}  |  **DEX:** {pair.get('dexId', '?')}",
        f"**Price (USD):** {price_usd}  |  **Price (native):** {price_native}",
        f"**Market Cap:** ${fmt_number(pair.get('marketCap'))}  |  **FDV:** ${fmt_number(pair.get('fdv'))}",
        f"**Liquidity (USD):** ${fmt_number(liquidity.get('usd'))}",
        f"**Volume 24h:** ${fmt_number(volume.get('h24'))}  |  **5m:** ${fmt_number(volume.get('m5'))}  |  **1h:** ${fmt_number(volume.get('h1'))}",
        f"**Price Change:** 5m: {price_change.get('m5', 'N/A')}%  |  1h: {price_change.get('h1', 'N/A')}%  |  24h: {price_change.get('h24', 'N/A')}%",
        f"**Txns 24h:** Buys: {txns.get('buys', 'N/A')}  |  Sells: {txns.get('sells', 'N/A')}",
        f"**Pair Address:** `{pair.get('pairAddress', 'N/A')}`",
        f"**Token Address:** `{base.get('address', 'N/A')}`",
        f"**URL:** {pair.get('url', 'N/A')}",
    ]
    return "\n".join(lines)


# ─────────────────────────────────────────────
# Input Models
# ─────────────────────────────────────────────

class SearchInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    query: str = Field(..., description="Token name, symbol, or contract address to search for (e.g. 'BONK', 'WIF', 'So11111...')", min_length=1, max_length=200)
    limit: Optional[int] = Field(default=5, description="Max number of pairs to return (1-20)", ge=1, le=20)

class TokenPairsInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    chain_id: str = Field(..., description="Blockchain ID (e.g. 'solana', 'ethereum', 'bsc', 'base', 'arbitrum')", min_length=1, max_length=50)
    token_address: str = Field(..., description="The token contract address", min_length=10, max_length=200)

class PairInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    chain_id: str = Field(..., description="Blockchain ID (e.g. 'solana', 'ethereum', 'bsc')", min_length=1, max_length=50)
    pair_address: str = Field(..., description="The specific pair/pool contract address", min_length=10, max_length=200)

class TrendingInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    limit: Optional[int] = Field(default=10, description="Max number of trending tokens to return (1-30)", ge=1, le=30)

class MultiTokenInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    chain_id: str = Field(..., description="Blockchain ID (e.g. 'solana', 'ethereum', 'bsc')", min_length=1, max_length=50)
    token_addresses: str = Field(..., description="Comma-separated token addresses (up to 30)", min_length=10, max_length=2000)


# ─────────────────────────────────────────────
# Tools
# ─────────────────────────────────────────────

@mcp.tool(
    name="dex_search_pairs",
    annotations={
        "title": "Search DEX Pairs by Token Name or Address",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    }
)
async def dex_search_pairs(params: SearchInput) -> str:
    """Search DEX Screener for trading pairs by token name, symbol, or contract address.

    Returns real-time price, volume, liquidity, market cap, and price change data
    for matching pairs across all supported chains and DEXes.

    Args:
        params (SearchInput): Search parameters containing:
            - query (str): Token name, symbol, or contract address
            - limit (int): Max results to return (default 5)

    Returns:
        str: Markdown-formatted list of matching trading pairs with full market data
    """
    try:
        data = await dex_get(f"/latest/dex/search?q={params.query}")
        pairs = data.get("pairs") or []

        if not pairs:
            return f"No pairs found for '{params.query}'. Try a contract address for more precise results."

        pairs = pairs[:params.limit]
        result_lines = [f"## DEX Screener Search: `{params.query}`\n*Found {len(pairs)} pair(s)*\n"]
        for i, pair in enumerate(pairs, 1):
            result_lines.append(f"**Result {i}**")
            result_lines.append(format_pair(pair))
            result_lines.append("---")

        return "\n".join(result_lines)

    except Exception as e:
        return handle_error(e)


@mcp.tool(
    name="dex_get_token_pairs",
    annotations={
        "title": "Get All Pairs for a Token",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    }
)
async def dex_get_token_pairs(params: TokenPairsInput) -> str:
    """Get all trading pairs for a specific token address on a given chain.

    Useful for finding ALL pools/pairs a token trades in, comparing liquidity
    across different DEXes, and identifying the most liquid pair.

    Args:
        params (TokenPairsInput): Input containing:
            - chain_id (str): Chain name e.g. 'solana', 'ethereum', 'bsc', 'base'
            - token_address (str): Token contract address

    Returns:
        str: Markdown with all pairs sorted by liquidity, including price and volume data
    """
    try:
        data = await dex_get(f"/tokens/v1/{params.chain_id}/{params.token_address}")
        pairs = data if isinstance(data, list) else data.get("pairs", [])

        if not pairs:
            return f"No pairs found for token `{params.token_address}` on {params.chain_id}. Verify the chain ID and address."

        # Sort by liquidity descending
        pairs_sorted = sorted(pairs, key=lambda p: float(p.get("liquidity", {}).get("usd") or 0), reverse=True)

        base_name = pairs_sorted[0].get("baseToken", {}).get("name", "Token") if pairs_sorted else "Token"
        result_lines = [f"## {base_name} — All Pairs on {params.chain_id.upper()}\n*{len(pairs)} pair(s) found, sorted by liquidity*\n"]

        for i, pair in enumerate(pairs_sorted[:10], 1):
            result_lines.append(f"**Pair {i}**")
            result_lines.append(format_pair(pair))
            result_lines.append("---")

        return "\n".join(result_lines)

    except Exception as e:
        return handle_error(e)


@mcp.tool(
    name="dex_get_pair",
    annotations={
        "title": "Get Specific Trading Pair Data",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    }
)
async def dex_get_pair(params: PairInput) -> str:
    """Get real-time data for a specific trading pair by its pair/pool address.

    Use this when you have a specific pair address (from a previous search or
    from DEX Screener URL) and want the most precise data for that pool.

    Args:
        params (PairInput): Input containing:
            - chain_id (str): Blockchain ID e.g. 'solana', 'ethereum'
            - pair_address (str): The pair/pool contract address

    Returns:
        str: Detailed markdown with full pair data including OHLCV equivalent, txn counts
    """
    try:
        data = await dex_get(f"/latest/dex/pairs/{params.chain_id}/{params.pair_address}")
        pairs = data.get("pairs") or data.get("pair") or []

        if isinstance(pairs, dict):
            pairs = [pairs]

        if not pairs:
            return f"Pair not found: `{params.pair_address}` on {params.chain_id}."

        result_lines = [f"## Pair Detail — {params.chain_id.upper()}\n"]
        for pair in pairs:
            result_lines.append(format_pair(pair))
        return "\n".join(result_lines)

    except Exception as e:
        return handle_error(e)


@mcp.tool(
    name="dex_get_trending_tokens",
    annotations={
        "title": "Get Trending / Boosted Tokens on DEX Screener",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True
    }
)
async def dex_get_trending_tokens(params: TrendingInput) -> str:
    """Get the currently trending and boosted tokens on DEX Screener.

    Returns tokens with the most active boosts — a proxy for what's being
    heavily promoted or gaining attention right now. Great for content briefs
    and spotting narratives early.

    Args:
        params (TrendingInput): Input containing:
            - limit (int): Number of tokens to return (default 10, max 30)

    Returns:
        str: Markdown list of trending tokens with chain, description, and boost data
    """
    try:
        data = await dex_get("/token-boosts/top/v1")
        tokens = data if isinstance(data, list) else []

        if not tokens:
            return "No trending token data available right now. Try again in a moment."

        tokens = tokens[:params.limit]
        result_lines = ["## 🔥 Trending / Top Boosted Tokens on DEX Screener\n"]

        for i, token in enumerate(tokens, 1):
            links = token.get("links", [])
            link_strs = [f"[{l.get('label') or l.get('type', 'link')}]({l.get('url')})" for l in links if l.get("url")]
            result_lines.append(
                f"**{i}. {token.get('description', 'Unknown Token')}**\n"
                f"   Chain: `{token.get('chainId', 'N/A')}`  |  "
                f"Address: `{token.get('tokenAddress', 'N/A')}`\n"
                f"   Boosts: {token.get('totalAmount', 'N/A')}  |  "
                f"Amount: {token.get('amount', 'N/A')}\n"
                f"   {' | '.join(link_strs) if link_strs else ''}\n"
            )

        return "\n".join(result_lines)

    except Exception as e:
        return handle_error(e)


@mcp.tool(
    name="dex_get_latest_token_profiles",
    annotations={
        "title": "Get Latest Token Profiles on DEX Screener",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True
    }
)
async def dex_get_latest_token_profiles() -> str:
    """Get the most recently listed/updated token profiles on DEX Screener.

    Useful for discovering new token launches, tracking what's being newly
    listed, and generating early content about emerging tokens.

    Returns:
        str: Markdown list of the latest token profiles with chain and metadata
    """
    try:
        data = await dex_get("/token-profiles/latest/v1")
        tokens = data if isinstance(data, list) else []

        if not tokens:
            return "No recent token profiles found."

        tokens = tokens[:15]
        result_lines = ["## 🆕 Latest Token Profiles on DEX Screener\n"]

        for i, token in enumerate(tokens, 1):
            links = token.get("links", [])
            link_strs = [f"[{l.get('label') or l.get('type', 'link')}]({l.get('url')})" for l in links if l.get("url")]
            result_lines.append(
                f"**{i}. {token.get('description', 'Unknown')}**\n"
                f"   Chain: `{token.get('chainId', '?')}`  |  "
                f"Address: `{token.get('tokenAddress', '?')}`\n"
                f"   {' | '.join(link_strs) if link_strs else 'No links'}\n"
            )

        return "\n".join(result_lines)

    except Exception as e:
        return handle_error(e)


@mcp.tool(
    name="dex_get_multi_token_pairs",
    annotations={
        "title": "Batch Lookup Multiple Tokens at Once",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    }
)
async def dex_get_multi_token_pairs(params: MultiTokenInput) -> str:
    """Fetch pair data for multiple token addresses in a single call (up to 30 tokens).

    Use this to compare multiple tokens at once or build a portfolio snapshot.

    Args:
        params (MultiTokenInput): Input containing:
            - chain_id (str): Blockchain ID
            - token_addresses (str): Comma-separated list of token addresses (max 30)

    Returns:
        str: Markdown with the top pair for each token found
    """
    try:
        addresses = params.token_addresses.replace(" ", "")
        data = await dex_get(f"/tokens/v1/{params.chain_id}/{addresses}")
        pairs = data if isinstance(data, list) else data.get("pairs", [])

        if not pairs:
            return "No pairs found for the provided token addresses."

        # Group by base token address
        seen = {}
        for pair in pairs:
            addr = pair.get("baseToken", {}).get("address", "")
            liq = float(pair.get("liquidity", {}).get("usd") or 0)
            if addr not in seen or liq > float(seen[addr].get("liquidity", {}).get("usd") or 0):
                seen[addr] = pair

        result_lines = [f"## Batch Token Lookup — {params.chain_id.upper()}\n*{len(seen)} token(s) found*\n"]
        for i, pair in enumerate(seen.values(), 1):
            result_lines.append(f"**Token {i}**")
            result_lines.append(format_pair(pair))
            result_lines.append("---")

        return "\n".join(result_lines)

    except Exception as e:
        return handle_error(e)


@mcp.tool(
    name="dex_morning_brief",
    annotations={
        "title": "Generate a Crypto Morning Brief",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True
    }
)
async def dex_morning_brief() -> str:
    """Generate a morning market brief pulling trending tokens and latest profiles.

    Combines trending boosted tokens + latest new token profiles into a single
    structured brief. Perfect for daily content creation, PMC clip ideas,
    and starting your trading session with market context.

    Returns:
        str: Full morning brief markdown with trending tokens and new launches
    """
    try:
        trending_data = await dex_get("/token-boosts/top/v1")
        new_data = await dex_get("/token-profiles/latest/v1")

        trending = (trending_data if isinstance(trending_data, list) else [])[:8]
        new_tokens = (new_data if isinstance(new_data, list) else [])[:5]

        lines = [
            "# 🌅 DEX Screener Morning Brief",
            f"*Powered by DEX Screener Public API via OpenClaw/Claude*\n",
            "---",
            "## 🔥 Top Trending / Boosted Tokens\n"
        ]

        for i, token in enumerate(trending, 1):
            lines.append(
                f"**{i}. {token.get('description', 'Unknown')}** "
                f"| Chain: `{token.get('chainId', '?')}` "
                f"| Boosts: {token.get('totalAmount', '?')} "
                f"| `{token.get('tokenAddress', '?')[:12]}...`"
            )

        lines.append("\n---")
        lines.append("## 🆕 Newly Listed Tokens\n")

        for i, token in enumerate(new_tokens, 1):
            lines.append(
                f"**{i}. {token.get('description', 'Unknown')}** "
                f"| Chain: `{token.get('chainId', '?')}` "
                f"| `{token.get('tokenAddress', '?')[:12]}...`"
            )

        lines.append("\n---")
        lines.append("*Use `dex_search_pairs` to deep-dive any token above.*")

        return "\n".join(lines)

    except Exception as e:
        return handle_error(e)


# ─────────────────────────────────────────────
# Run
# ─────────────────────────────────────────────
if __name__ == "__main__":
    mcp.run()
