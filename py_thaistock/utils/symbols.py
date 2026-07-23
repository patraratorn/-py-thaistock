"""Symbol normalization utilities."""


def normalize_symbol(symbol: str) -> str:
    """Normalize a stock symbol to uppercase, whitespace-trimmed form.

    Args:
        symbol: Raw symbol input, e.g. " ptt ", "Ptt", "PTT"

    Returns:
        Uppercase trimmed symbol: "PTT"

    >>> normalize_symbol(" ptt ")
    'PTT'
    >>> normalize_symbol("Ptt")
    'PTT'
    >>> normalize_symbol("PTT")
    'PTT'
    """
    return symbol.strip().upper()


def normalize_symbols(symbols: list[str]) -> list[str]:
    """Normalize a list of symbols.

    Args:
        symbols: List of raw symbol inputs.

    Returns:
        List of normalized symbols, duplicates removed, preserving order.
    """
    seen: set[str] = set()
    result: list[str] = []
    for s in symbols:
        ns = normalize_symbol(s)
        if ns not in seen:
            seen.add(ns)
            result.append(ns)
    return result


def is_valid_symbol_format(symbol: str) -> bool:
    """Check if a symbol has a valid format (1-8 uppercase alphanumeric chars).

    Args:
        symbol: The symbol to check (should already be normalized).

    Returns:
        True if the format looks valid.
    """
    s = normalize_symbol(symbol)
    return 1 <= len(s) <= 8 and s.replace("-", "").replace("&", "").isalnum()
