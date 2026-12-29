"""Every Critical and Important finding of the batch reviews (work/review/rNN.md) is settled in docs/review-findings.tsv.

    python -X utf8 tools/check_reviews.py           exit 1 on a finding that is open, or whose record no longer holds
    python -X utf8 tools/check_reviews.py --open    rows to paste for findings without a record

Columns: batch, id, severity, reviewed (digest of the English the reviewer saw), disposition, reason.
fixed = the English has changed since the review; kept = it has not, and the reason says why."""
import re
import sys
from pathlib import Path

import batches

LEDGER = batches.ROOT / "docs/review-findings.tsv"
REVIEWS = batches.ROOT / "work/review"
ID = re.compile(r"(?:\d+|exe|item):[0-9A-F]+")


def findings(report):
    """[(id, severity)] of one report's Critical and Important findings, one per line, with or without a bullet."""
    out, severity, seen = [], None, set()
    for line in report.split("===FIXES===")[0].splitlines():
        line = line.strip().removeprefix("- ")
        if line.startswith("#"):
            severity = next((s for s in ("Critical", "Important") if s in line), None)
            seen.add(severity)
        elif severity and line and (ID.search(line) or not re.match(r"none\b", line, re.I)):
            ids = ID.findall(line.split(" - ")[0])
            if not ids:
                raise ValueError(f"no id in: {line[:80]}")
            out += [(i, severity) for i in ids]
    if not {"Critical", "Important"} <= seen:
        raise ValueError("no Critical or no Important section")
    return out


def problems(found, ledger, now):
    """found and ledger: {(batch, id): row}; now: {id: digest of today's English}."""
    bad = [f"{b} {i}: {row['severity']} finding has no record" for (b, i), row in found.items() if (b, i) not in ledger]
    for key, row in ledger.items():
        name, same = " ".join(key), now.get(key[1]) == row["reviewed"]
        if key not in found or found[key]["reviewed"] != row["reviewed"]:
            bad.append(f"{name}: the record is not about the reviewed text")
        elif row["disposition"] == "fixed" and same:
            bad.append(f"{name}: marked fixed, still the reviewed wording")
        elif row["disposition"] == "kept" and (not same or len(row["reason"]) < 8):
            bad.append(f"{name}: kept needs the reviewed wording and a reason")
        elif row["disposition"] not in ("fixed", "kept"):
            bad.append(f"{name}: disposition {row['disposition']!r}")
    return bad


def main(argv):
    found = {}
    for path in sorted(REVIEWS.glob("r[0-9][0-9].md")):
        seen = dict(line.split("\t") for line in Path(f"{path.with_suffix('.txt')}.hashes").read_text("utf-8").splitlines())
        for i, severity in findings(path.read_text("utf-8")):
            found[path.stem, i] = {"severity": severity, "reviewed": seen[i]}
    if not found:
        sys.exit(f"no reviews in {REVIEWS}")
    lines = [line.split("\t") for line in LEDGER.read_text("utf-8").splitlines()] if LEDGER.exists() else [[]]
    ledger = {(r[0], r[1]): dict(zip(lines[0], r)) for r in lines[1:]}
    now = {i: batches.digest(e["en"]) for i, e in batches.index().items()}
    if argv == ["--open"]:
        for (b, i), row in found.items():
            if (b, i) not in ledger:
                print(b, i, row["severity"], row["reviewed"], "kept" if now[i] == row["reviewed"] else "fixed", "", sep="\t")
        return 0
    bad = problems(found, ledger, now)
    print("\n".join(bad) or f"{len(ledger)} review findings settled")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
