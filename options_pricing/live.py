"""Live option-chain fetch from Yahoo Finance (stdlib only).

Yahoo's options endpoint needs a cookie + crumb handshake; this module
does it with ``urllib`` so notebooks need no extra dependency.  Quotes
are whatever Yahoo last published — outside US market hours that is
the previous close, so callers must surface ``quote_time`` and treat
the chain as a snapshot, not a tradable feed.
"""

from __future__ import annotations

import http.cookiejar
import json
import urllib.parse
import urllib.error
import urllib.request
from datetime import datetime, timezone

__all__ = ["fetch_option_chain", "fetch_quote", "parse_option_chain"]

_UA = {"User-Agent": "Mozilla/5.0"}


def _opener_with_crumb():
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar))
    try:
        opener.open(urllib.request.Request("https://fc.yahoo.com", headers=_UA),
                    timeout=30).read()
    except urllib.error.HTTPError:
        pass  # 404 is expected; the cookie is what matters
    crumb = opener.open(urllib.request.Request(
        "https://query1.finance.yahoo.com/v1/test/getcrumb", headers=_UA),
        timeout=30).read().decode()
    return opener, crumb


def _get_json(opener, url: str) -> dict:
    return json.loads(opener.open(
        urllib.request.Request(url, headers=_UA), timeout=30).read())


def parse_option_chain(payload: dict) -> dict:
    """Normalise a Yahoo options payload into plain dicts."""
    result = payload["optionChain"]["result"][0]
    quote = result.get("quote", {})
    chain = result["options"][0]
    contracts = []
    for side in ("calls", "puts"):
        for c in chain.get(side, []):
            contracts.append({
                "type": "call" if side == "calls" else "put",
                "strike": c["strike"],
                "bid": c.get("bid", 0.0), "ask": c.get("ask", 0.0),
                "last": c.get("lastPrice", 0.0),
                "volume": c.get("volume", 0) or 0,
                "open_interest": c.get("openInterest", 0) or 0,
                "vendor_iv": c.get("impliedVolatility", 0.0),
                "in_the_money": bool(c.get("inTheMoney", False)),
                "contract_symbol": c.get("contractSymbol", ""),
            })
    return {
        "symbol": result["underlyingSymbol"],
        "spot": quote.get("regularMarketPrice"),
        "quote_time": quote.get("regularMarketTime"),
        "expirations": [datetime.fromtimestamp(ts, timezone.utc).date()
                        for ts in result["expirationDates"]],
        "expiry": datetime.fromtimestamp(chain["expirationDate"],
                                         timezone.utc).date(),
        "contracts": contracts,
    }


def fetch_option_chain(symbol: str, expiry=None) -> dict:
    """Fetch the chain for ``symbol``; ``expiry`` a date or None (nearest)."""
    opener, crumb = _opener_with_crumb()
    url = (f"https://query2.finance.yahoo.com/v7/finance/options/"
           f"{urllib.parse.quote(symbol)}?crumb={urllib.parse.quote(crumb)}")
    if expiry is not None:
        ts = int(datetime(expiry.year, expiry.month, expiry.day,
                          tzinfo=timezone.utc).timestamp())
        url += f"&date={ts}"
    return parse_option_chain(_get_json(opener, url))


def fetch_quote(symbol: str) -> dict:
    """Spot, dividend yield and quote time for ``symbol``."""
    opener, crumb = _opener_with_crumb()
    url = (f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/"
           f"{urllib.parse.quote(symbol)}?modules=summaryDetail,price"
           f"&crumb={urllib.parse.quote(crumb)}")
    result = _get_json(opener, url)["quoteSummary"]["result"][0]
    div = result.get("summaryDetail", {}).get("dividendYield", {})
    price = result.get("price", {})
    return {
        "symbol": symbol,
        "spot": price.get("regularMarketPrice", {}).get("raw"),
        "quote_time": price.get("regularMarketTime"),
        "dividend_yield": div.get("raw", 0.0) or 0.0,
    }
