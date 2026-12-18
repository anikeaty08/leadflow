"""Reasons are assembled from the awarded signals only, so they cannot invent facts."""


def build(tier: str, points: int, labels: dict[str, str], flags: list[str]) -> str:
    parts = [labels[k] for k, v in labels.items() if v and not v.startswith(("no ", "authority unknown"))]
    gaps = [labels[k] for k, v in labels.items() if v and v.startswith(("no ", "authority unknown"))]
    text = f"{tier.upper()} ({points}/100): " + (", ".join(parts) if parts else "no qualifying signals")
    if gaps:
        text += f". Missing: {', '.join(gaps)}"
    if flags:
        text += f". Flags: {', '.join(flags)}"
    return text
