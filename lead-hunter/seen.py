#!/usr/bin/env python3
"""Check or record companies already pitched, without putting their names in this public repo.

    python3 lead-hunter/seen.py check "Naïve" "HIVER agency" "Acme Inc"   # prints NEW or SEEN per name
    python3 lead-hunter/seen.py add "Acme Inc" "Other Co"                 # records them in state/seen.txt
"""
import datetime as dt
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from leadhunter.output import load_seen  # noqa: E402
from leadhunter.text import company_keys  # noqa: E402

PATH = HERE / "state" / "seen.txt"


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "add"):
        sys.exit(__doc__)
    seen = load_seen(PATH)
    names = sys.argv[2:]
    if sys.argv[1] == "check":
        for n in names:
            print(("SEEN " if any(k in seen for k in company_keys(n)) else "NEW  ") + n)
        return
    today = dt.date.today().isoformat()
    new = [k for n in names for k in company_keys(n) if k not in seen]
    with PATH.open("a") as f:
        for k in dict.fromkeys(new):
            f.write(f"{k} {today}\n")
    print(f"recorded {len(set(new))} new company keys")


if __name__ == "__main__":
    main()
