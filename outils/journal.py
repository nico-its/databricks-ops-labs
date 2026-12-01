"""Journal à un seul niveau sur stderr : `[<outil>] HH:MM:SSZ message`."""
import sys
from datetime import datetime, timezone

from sans_secret import sans_secret


def journal(outil: str, message: str) -> None:
    print(f"[{outil}] {datetime.now(timezone.utc):%H:%M:%S}Z {sans_secret(message)}", file=sys.stderr)
