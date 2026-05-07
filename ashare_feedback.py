#!/usr/bin/env python3
"""A-share market data feedback tool.

Fetches near-real-time China A-share quote parameters from Tencent's public
quote endpoint and prints a concise JSON payload for dashboards, scripts, or
manual checks. The script uses only Python's standard library so it can run in
minimal environments.

Examples:
    python ashare_feedback.py 600519 000001.SZ sh000001 --pretty
    python ashare_feedback.py --watch 5 600519 000001
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Iterable
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen

TENCENT_QUOTE_URL = "https://qt.gtimg.cn/q="
DEFAULT_TIMEOUT_SECONDS = 8


@dataclass(frozen=True)
class AShareQuote:
    """Normalized quote parameters for one A-share symbol."""

    symbol: str
    market_symbol: str
    name: str
    last_price: float
    previous_close: float
    open_price: float
    high: float
    low: float
    volume_lots: int
    amount_yuan: float
    bid_price: float
    ask_price: float
    turnover_rate_percent: float | None
    pe_ratio: float | None
    price_change: float
    percent_change: float
    quote_time: str
    source: str = "Tencent qt.gtimg.cn"


class QuoteFetchError(RuntimeError):
    """Raised when quotes cannot be downloaded or parsed."""


def normalize_symbol(symbol: str) -> str:
    """Convert common A-share symbol formats to Tencent's market prefix format.

    Accepted examples: ``600519``, ``600519.SH``, ``SH600519``, ``000001.SZ``,
    ``sz000001``. Index symbols such as ``000001.SH`` are normalized to
    ``sh000001`` as well.
    """

    cleaned = symbol.strip().lower().replace("_", "").replace("-", "")
    if not cleaned:
        raise ValueError("symbol must not be empty")

    if cleaned.startswith(("sh", "sz")) and len(cleaned) == 8:
        return cleaned

    if "." in cleaned:
        code, market = cleaned.split(".", 1)
        if market in {"sh", "ss"}:
            return f"sh{code}"
        if market in {"sz", "she"}:
            return f"sz{code}"
        raise ValueError(f"unsupported market suffix in symbol: {symbol}")

    if cleaned.isdigit() and len(cleaned) == 6:
        if cleaned.startswith(("5", "6", "9")):
            return f"sh{cleaned}"
        if cleaned.startswith(("0", "1", "2", "3")):
            return f"sz{cleaned}"

    raise ValueError(
        "unsupported symbol format; use 600519, 600519.SH, SH600519, 000001.SZ, or SZ000001"
    )


def _to_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_optional_float(value: str) -> float | None:
    parsed = _to_float(value, default=float("nan"))
    if parsed != parsed:  # NaN check without importing math.
        return None
    return parsed


def _to_int(value: str, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def build_quote_url(symbols: Iterable[str]) -> str:
    normalized = [normalize_symbol(symbol) for symbol in symbols]
    if not normalized:
        raise ValueError("provide at least one symbol")
    return TENCENT_QUOTE_URL + quote(",".join(normalized), safe=",")


def fetch_raw_quotes(symbols: Iterable[str], timeout: int = DEFAULT_TIMEOUT_SECONDS) -> str:
    url = build_quote_url(symbols)
    try:
        with urlopen(url, timeout=timeout) as response:  # nosec B310: user-requested public quote endpoint.
            return response.read().decode("gbk", errors="replace")
    except URLError as exc:
        raise QuoteFetchError(f"failed to fetch quote data: {exc}") from exc


def parse_tencent_quotes(raw_text: str) -> list[AShareQuote]:
    """Parse Tencent quote response text into normalized quote objects."""

    quotes: list[AShareQuote] = []
    for line in raw_text.splitlines():
        line = line.strip().rstrip(";")
        if not line or '="' not in line:
            continue

        variable, payload = line.split('="', 1)
        payload = payload.rstrip('"')
        fields = payload.split("~")
        if len(fields) < 45 or not fields[1]:
            continue

        market_symbol = variable.removeprefix("v_")
        last_price = _to_float(fields[3])
        previous_close = _to_float(fields[4])
        price_change = last_price - previous_close if previous_close else _to_float(fields[31])
        percent_change = (price_change / previous_close * 100) if previous_close else _to_float(fields[32])

        quote_time_raw = fields[30]
        quote_time = quote_time_raw
        if len(quote_time_raw) == 14 and quote_time_raw.isdigit():
            quote_time = datetime.strptime(quote_time_raw, "%Y%m%d%H%M%S").isoformat(sep=" ")

        quotes.append(
            AShareQuote(
                symbol=fields[2],
                market_symbol=market_symbol,
                name=fields[1],
                last_price=last_price,
                previous_close=previous_close,
                open_price=_to_float(fields[5]),
                high=_to_float(fields[33]),
                low=_to_float(fields[34]),
                volume_lots=_to_int(fields[6]),
                amount_yuan=_to_float(fields[37]) * 10_000,
                bid_price=_to_float(fields[9]),
                ask_price=_to_float(fields[19]),
                turnover_rate_percent=_to_optional_float(fields[38]),
                pe_ratio=_to_optional_float(fields[39]),
                price_change=round(price_change, 4),
                percent_change=round(percent_change, 4),
                quote_time=quote_time,
            )
        )
    return quotes


def get_quotes(symbols: Iterable[str], timeout: int = DEFAULT_TIMEOUT_SECONDS) -> list[AShareQuote]:
    return parse_tencent_quotes(fetch_raw_quotes(symbols, timeout=timeout))


def quotes_to_json(quotes: Iterable[AShareQuote], pretty: bool = False) -> str:
    payload = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "quotes": [asdict(quote_item) for quote_item in quotes],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2 if pretty else None)


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch timely China A-share quote parameters and output JSON."
    )
    parser.add_argument("symbols", nargs="+", help="A-share symbols, e.g. 600519 000001.SZ sh000001")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    parser.add_argument("--timeout", type=positive_int, default=DEFAULT_TIMEOUT_SECONDS, help="HTTP timeout seconds")
    parser.add_argument("--watch", type=positive_int, metavar="SECONDS", help="Refresh every N seconds until interrupted")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = create_parser().parse_args(argv)
    while True:
        try:
            quotes = get_quotes(args.symbols, timeout=args.timeout)
        except (ValueError, QuoteFetchError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

        print(quotes_to_json(quotes, pretty=args.pretty), flush=True)
        if not args.watch:
            return 0
        time.sleep(args.watch)


if __name__ == "__main__":
    raise SystemExit(main())
