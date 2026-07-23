"""Symbol normalization utilities and SET symbol registry."""

from __future__ import annotations


# Known SET symbols that Yahoo Finance CANNOT find.
# Maps SET symbol → manual overrides or known issues.
# Updated as the community reports issues.
SYMBOL_ISSUES: dict[str, str] = {
    # mai stocks — Yahoo Finance has limited mai coverage
    "U": "mai:U — mai stocks may not be on Yahoo Finance. Use SET website directly.",
    "BROOK": "mai:BROOK — mai stocks may not be on Yahoo Finance.",
    "TVD": "mai:TVD — mai stocks may not be on Yahoo Finance.",
    # Delisted / merged
    "DTAC": "DTAC was delisted (merged into TRUE in 2023).",
    "TRUE": "TRUE",  # Works
    # Common DRs — sometimes confused with foreign stocks
    "PTT-F": "Preferred share (หุ้นบุริมสิทธิ) of PTT",
    "PTT-R": "NVDR of PTT (ใบแสดงสิทธิในหลักทรัพย์)",
}

# mai stocks we know exist but Yahoo Finance doesn't cover
MAI_SYMBOLS: set[str] = {
    "U", "BROOK", "TVD", "TVDH", "UREKA", "UBIS", "SANKO",
    "QLT", "PICO", "PAF", "MGT", "KASET", "JUTHA", "IRC",
    "FVC", "EFORL", "DIMET", "CHO", "CHOW", "CIG", "BST",
    "BGT", "AUCT", "AQUA", "AMC", "AIRA", "AF", "ADAM",
}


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


def is_mai_stock(symbol: str) -> bool:
    """Check if a symbol is a known mai-listed stock.

    Args:
        symbol: Normalized symbol.

    Returns:
        True if the stock is listed on mai.
    """
    return normalize_symbol(symbol) in MAI_SYMBOLS


def get_symbol_info(symbol: str) -> str | None:
    """Get additional information about a symbol's status.

    Args:
        symbol: Normalized symbol.

    Returns:
        Description string or None if no special info.
    """
    return SYMBOL_ISSUES.get(normalize_symbol(symbol))
