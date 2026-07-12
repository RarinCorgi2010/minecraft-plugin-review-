#!/usr/bin/env python3
"""
validate-findings.py — Validate a findings.json against the minecraft-plugin-reviewer schema.

Usage:
    python validate-findings.py findings.json
    python validate-findings.py findings.json --strict   # fail on warnings too
"""

import sys
import json
from pathlib import Path

VALID_SEVERITIES = {"dupe-exploit", "server-crash", "data-loss", "blocking",
                    "important", "nit", "improvement", "praise"}
VALID_CATEGORIES = {"exploit", "thread-safety", "state-lifecycle", "config",
                    "logic-conflict", "performance", "api-misuse"}
VALID_PLATFORMS  = {"Bukkit", "Spigot", "Paper", "Folia", "unknown"}


def validate(data: dict, strict: bool) -> tuple[list, list]:
    errors   = []
    warnings = []

    def err(msg):  errors.append(f"❌ {msg}")
    def warn(msg): warnings.append(f"⚠️  {msg}")

    # Top-level required fields
    for field in ["version", "scan_id", "plugin_name", "platform", "pipeline", "confirmed", "dismissed", "summary"]:
        if field not in data:
            err(f"Missing required field: '{field}'")

    # Platform
    if "platform" in data and data["platform"] not in VALID_PLATFORMS:
        warn(f"Unknown platform: '{data['platform']}' (expected one of {VALID_PLATFORMS})")

    # Pipeline
    pipeline = data.get("pipeline", {})
    for key in ["hunter_found", "skeptic_challenged", "referee_confirmed"]:
        if key not in pipeline:
            warn(f"pipeline.{key} missing")
        elif not isinstance(pipeline[key], int):
            err(f"pipeline.{key} must be integer")

    # Confirmed findings
    for i, finding in enumerate(data.get("confirmed", [])):
        prefix = f"confirmed[{i}]"

        for field in ["id", "severity", "category", "file", "lines", "title", "description", "scenario", "fix"]:
            if field not in finding:
                err(f"{prefix}: Missing required field '{field}'")

        if "id" in finding and not finding["id"].startswith("H-"):
            warn(f"{prefix}: id '{finding['id']}' should match pattern H-N")

        if "severity" in finding and finding["severity"] not in VALID_SEVERITIES:
            err(f"{prefix}: Invalid severity '{finding['severity']}'")

        if "category" in finding and finding["category"] not in VALID_CATEGORIES:
            warn(f"{prefix}: Unknown category '{finding['category']}'")

        if "confidence" in finding:
            c = finding["confidence"]
            if not isinstance(c, int) or not (0 <= c <= 100):
                err(f"{prefix}: confidence must be integer 0–100 (got {c!r})")
            if finding.get("fix_eligible") and c < 75:
                err(f"{prefix}: fix_eligible=true but confidence={c} < 75")

        if "description" in finding and len(finding["description"]) < 20:
            warn(f"{prefix}: description seems too short ({len(finding['description'])} chars)")

        if "scenario" in finding and "→" not in finding["scenario"] and "->" not in finding["scenario"]:
            warn(f"{prefix}: scenario should describe a flow with → or ->")

    # Dismissed
    for i, finding in enumerate(data.get("dismissed", [])):
        for field in ["id", "title", "reason"]:
            if field not in finding:
                err(f"dismissed[{i}]: Missing required field '{field}'")

    # Summary cross-check
    summary = data.get("summary", {})
    confirmed_count = len(data.get("confirmed", []))
    if summary.get("total_confirmed") != confirmed_count:
        warn(f"summary.total_confirmed ({summary.get('total_confirmed')}) "
             f"doesn't match confirmed array length ({confirmed_count})")

    return errors, warnings


def main():
    strict = "--strict" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]

    if not args:
        print("Usage: validate-findings.py findings.json [--strict]")
        sys.exit(1)

    path = Path(args[0])
    if not path.exists():
        print(f"❌ File not found: {path}")
        sys.exit(1)

    with open(path) as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON: {e}")
            sys.exit(1)

    errors, warnings = validate(data, strict)

    if errors:
        print(f"\n{'─'*45}")
        print(f"Validation FAILED — {len(errors)} error(s), {len(warnings)} warning(s)")
        print()
        for e in errors:   print(e)
        for w in warnings: print(w)
        sys.exit(1)
    elif warnings and strict:
        print(f"\n{'─'*45}")
        print(f"Validation FAILED (strict) — 0 errors, {len(warnings)} warning(s)")
        for w in warnings: print(w)
        sys.exit(1)
    else:
        print(f"\n✅ Valid findings.json")
        print(f"   {len(data.get('confirmed', []))} confirmed · "
              f"{len(data.get('dismissed', []))} dismissed · "
              f"{len(warnings)} warning(s)")
        if warnings:
            for w in warnings: print(f"   {w}")


if __name__ == "__main__":
    main()
