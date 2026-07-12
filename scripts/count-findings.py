#!/usr/bin/env python3
"""
count-findings.py — Parse a minecraft-plugin-reviewer report and print summary.

Usage:
    python count-findings.py report.md
    cat report.md | python count-findings.py
    python count-findings.py report.md --json   # output machine-readable JSON
"""

import sys
import re
import json
from collections import defaultdict

SEVERITY_ICONS = {
    "🔴💰": "dupe-exploit",
    "🔴💥": "server-crash",
    "🔴📦": "data-loss",
    "🔴":   "blocking",
    "🟠":   "important",
    "🟡":   "nit",
    "🔵":   "improvement",
    "🌟":   "praise",
}

def parse_report(text: str) -> dict:
    counts = defaultdict(int)
    files = set()
    findings = []
    pipeline = {}

    for line in text.splitlines():
        # Pipeline summary line
        m = re.search(r"Hunter found (\d+).*?Skeptic challenged (\d+).*?Referee confirmed (\d+)", line)
        if m:
            pipeline = {
                "hunter_found": int(m.group(1)),
                "skeptic_challenged": int(m.group(2)),
                "referee_confirmed": int(m.group(3))
            }

        # Finding headers: ### N. Title [ICON]
        if re.match(r"^### \d+\.", line):
            matched_severity = None
            # Check multi-char icons first (longer matches take priority)
            for icon in ["🔴💰", "🔴💥", "🔴📦"]:
                if icon in line:
                    matched_severity = SEVERITY_ICONS[icon]
                    break
            if not matched_severity:
                for icon in ["🔴", "🟠", "🟡", "🔵", "🌟"]:
                    if icon in line:
                        matched_severity = SEVERITY_ICONS[icon]
                        break
            if matched_severity:
                counts[matched_severity] += 1
                title = re.sub(r"^### \d+\.\s*", "", line).strip()
                for icon in SEVERITY_ICONS:
                    title = title.replace(icon, "").strip()
                findings.append((matched_severity, title))

        # File citations
        m = re.search(r"^File:\s+([^\s:(]+)", line)
        if m:
            files.add(m.group(1))

    return {
        "counts": dict(counts),
        "files": sorted(files),
        "findings": findings,
        "pipeline": pipeline,
        "total": sum(counts.values()),
    }


def print_summary(result: dict) -> None:
    p = result["pipeline"]
    print(f"\n🎮 Minecraft Plugin Review Summary")
    print(f"{'─' * 45}")

    if p:
        print(f"Pipeline:  Hunter {p.get('hunter_found','?')} → "
              f"Skeptic challenged {p.get('skeptic_challenged','?')} → "
              f"Confirmed {p.get('referee_confirmed','?')}")

    print(f"Files cited: {len(result['files'])}")
    if result['files']:
        for f in result['files']:
            print(f"  · {f}")

    print(f"\nFindings: {result['total']} confirmed")
    order = ["dupe-exploit", "server-crash", "data-loss", "blocking",
             "important", "nit", "improvement", "praise"]

    icon_map = {v: k for k, v in SEVERITY_ICONS.items() if len(k) <= 2}
    icon_map["dupe-exploit"] = "🔴💰"
    icon_map["server-crash"] = "🔴💥"
    icon_map["data-loss"]    = "🔴📦"

    for sev in order:
        n = result["counts"].get(sev, 0)
        if n:
            icon = icon_map.get(sev, "?")
            print(f"  {icon} {sev:<15} {n}")

    if result["findings"]:
        print("\nAll findings:")
        for sev, title in result["findings"]:
            icon = icon_map.get(sev, "?")
            print(f"  {icon} {title}")
    print()


def main():
    output_json = "--json" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]

    if args:
        with open(args[0]) as f:
            text = f.read()
    else:
        text = sys.stdin.read()

    result = parse_report(text)

    if output_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_summary(result)


if __name__ == "__main__":
    main()
