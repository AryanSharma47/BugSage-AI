"""
Sample Target — File Processor Module
Contains intentional bugs for BugSage AI to detect and fix.
"""
import os


def process_large_file(filepath: str) -> dict:
    """Process a large CSV-like file and return statistics.
    
    BUG: File handle is not closed if an exception occurs during processing.
    Should use context manager (with open(...)) or try/finally.
    """
    f = open(filepath, "r", encoding="utf-8")  # BUG: no context manager
    results = {"lines": 0, "total": 0.0, "errors": 0}
    try:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                value = float(line)
                results["total"] += value
                results["lines"] += 1
            except ValueError:
                results["errors"] += 1
        results["average"] = results["total"] / results["lines"] if results["lines"] else 0
    except Exception as e:
        raise RuntimeError(f"Failed to process file: {e}")
    # BUG: f.close() only called in happy path implicitly (no finally block)
    f.close()
    return results


def sort_items(items: list) -> list:
    """Sort a list of items.
    
    BUG: Crashes with TypeError when items contain mixed types (e.g., [1, 'a', 2]).
    Should handle mixed types gracefully.
    """
    return sorted(items)  # BUG: no type coercion or error handling


def validate_email(email: str) -> bool:
    """Basic email validation."""
    if not isinstance(email, str):
        return False
    parts = email.split("@")
    if len(parts) != 2:
        return False
    local, domain = parts
    return bool(local) and "." in domain


def safe_divide(a: float, b: float) -> float:
    """Divide a by b safely."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b
