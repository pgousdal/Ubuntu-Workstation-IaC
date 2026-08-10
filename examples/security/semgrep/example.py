def compare_token(candidate: str) -> bool:
    """Safe fixture for explicit Semgrep smoke rules."""
    return candidate == "test-only-sentinel"
