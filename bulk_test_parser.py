#!/usr/bin/env python3
"""Bulk-test parser.py against a corpus. Usage: python bulk_test_parser.py corpus/"""
import argparse
import json
import os
import sys
from collections import Counter

from parser import parse_and_match
from email_loader import load_emails, load_email_directory

ENTITIES = ["john", "smith", "admin", "user", "test", "info", "support",
            "contact", "hello", "name", "mail", "webmaster", "postmaster",
            "noreply", "no-reply", "newsletter", "billing", "sales",
            "first", "last", "service", "account", "notification"]


def _load(path):
    if os.path.isdir(path):
        return load_email_directory(path)
    return load_emails(path)


def run(emails, entities, expected_map=None):
    n_parsed = n_failed = n_matches = 0
    mtype_counts = Counter()
    parse_errors = Counter()
    mismatches = []

    for email in emails:
        try:
            r = parse_and_match(email, entities)
        except ValueError:
            n_failed += 1
            parse_errors["ValueError"] += 1
            if expected_map and expected_map.get(email) is True:
                mismatches.append(email)
            continue
        except TypeError:
            n_failed += 1
            parse_errors["TypeError"] += 1
            if expected_map and expected_map.get(email) is True:
                mismatches.append(email)
            continue

        n_parsed += 1
        if r["has_matches"]:
            n_matches += 1
        for m in r["matches"]:
            for t in m["match_types"]:
                mtype_counts[t] += 1
        if expected_map and expected_map.get(email) is False:
            mismatches.append(email)

    return {"n_total": len(emails), "n_parsed": n_parsed,
            "n_failed": n_failed, "n_matches": n_matches,
            "match_types": dict(mtype_counts.most_common()),
            "parse_errors": dict(parse_errors),
            "mismatches": mismatches[:50]}


def _expected_map(path):
    files = [os.path.join(path, f) for f in os.listdir(path)
             if f.endswith((".json", ".csv"))] if os.path.isdir(path) else [path]
    result = {}
    for fp in files:
        if fp.endswith(".json"):
            with open(fp) as fh:
                raw = json.load(fh)
            if raw and isinstance(raw[0], dict) and "expected_valid" in raw[0]:
                result.update({r["email"]: r["expected_valid"] for r in raw})
        elif fp.endswith(".csv"):
            import csv
            with open(fp, newline="") as fh:
                rows = list(csv.DictReader(fh))
            if rows and "expected_valid" in rows[0]:
                result.update({r["email"]: r["expected_valid"].lower()
                               in ("true", "1", "yes") for r in rows})
    return result or None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("corpus")
    p.add_argument("--entities", default=",".join(ENTITIES))
    p.add_argument("--json-out", default=None)
    args = p.parse_args()

    emails = _load(args.corpus)
    entities = [e.strip() for e in args.entities.split(",") if e.strip()]
    exp_map = _expected_map(args.corpus)

    stats = run(emails, entities, exp_map)
    rate = stats["n_parsed"] / stats["n_total"] * 100 if stats["n_total"] else 0
    print(f"total={stats['n_total']} parsed={stats['n_parsed']} "
          f"({rate:.1f}%) failed={stats['n_failed']} "
          f"matched={stats['n_matches']}")
    if stats["match_types"]:
        print("match_types:", json.dumps(stats["match_types"]))
    if stats["parse_errors"]:
        print("errors:", json.dumps(stats["parse_errors"]))
    if stats["mismatches"]:
        print(f"mismatches: {len(stats['mismatches'])}")

    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump(stats, f, indent=2, default=str)

    if stats["mismatches"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
