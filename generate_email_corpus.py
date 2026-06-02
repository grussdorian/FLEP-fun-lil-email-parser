#!/usr/bin/env python3
"""Generate email corpus in txt, json, yaml, csv."""
import argparse
import csv
import json
import os
import random
import string

TLDS = ["com", "org", "net", "io", "co", "dev", "app", "info", "biz",
        "edu", "gov", "mil", "technology", "systems", "email", "cloud"]
ALPHA = string.ascii_lowercase + string.digits


def _rlocal(n=None):
    if n is None:
        n = random.randint(1, 30)
    atoms = []
    for _ in range(random.randint(1, 3)):
        k = max(1, n // random.randint(1, 3))
        atoms.append("".join(random.choice(ALPHA) for _ in range(k)))
    return ".".join(atoms)[:n]


def _rdomain(levels=None):
    if levels is None:
        levels = random.randint(2, 4)
    parts = ["".join(random.choice(ALPHA) for _ in range(random.randint(2, 10)))
             for _ in range(levels - 1)]
    parts.append(random.choice(TLDS))
    return ".".join(parts)


def _valid():
    return f"{_rlocal()}@{_rdomain()}"


def _corrupt(email):
    fns = [
        lambda e: e.replace("@", "", 1),
        lambda e: e + "@",
        lambda e: "@@" + e,
        lambda e: "@".join([e.split("@")[0], e.split("@")[1].replace(".", "", 1)]) if "@" in e else e,
        lambda e: e + " ",
        lambda e: " " + e,
        lambda e: e[:len(e)//2] + " " + e[len(e)//2:],
        lambda e: e.replace("@", "@@"),
        lambda e: e.split("@")[0] + "@",
        lambda e: "@" + e.split("@")[-1],
        lambda e: e[::-1],
    ]
    return random.choice(fns)(email)


def _garbage():
    return "".join(random.choice(string.printable[:94])
                   for _ in range(random.randint(1, 40)))


def generate(output_dir, n_valid=500, n_invalid=200):
    os.makedirs(output_dir, exist_ok=True)

    valid = [_valid() for _ in range(n_valid)]
    invalid = [_corrupt(_valid()) for _ in range(n_invalid // 2)]
    invalid += [_garbage() for _ in range(n_invalid // 2)]
    valid = list(dict.fromkeys(valid))
    invalid = list(dict.fromkeys(invalid))

    records = [{"email": e, "expected_valid": True} for e in valid] \
            + [{"email": e, "expected_valid": False} for e in invalid]
    random.shuffle(records)

    # txt
    with open(os.path.join(output_dir, "emails.txt"), "w") as f:
        for r in records:
            f.write(r["email"] + "\n")

    # json
    with open(os.path.join(output_dir, "emails.json"), "w") as f:
        json.dump(records, f, indent=2)

    # yaml
    try:
        import yaml
        with open(os.path.join(output_dir, "emails.yml"), "w") as f:
            yaml.safe_dump(records, f, default_flow_style=False)
    except ImportError:
        pass

    # csv
    with open(os.path.join(output_dir, "emails.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["email", "expected_valid"])
        w.writeheader()
        w.writerows(records)

    n_v = sum(1 for r in records if r["expected_valid"])
    n_i = sum(1 for r in records if not r["expected_valid"])
    print(f"Corpus: {n_v} valid + {n_i} invalid = {len(records)} total")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output-dir", default="./corpus")
    p.add_argument("--valid", type=int, default=500)
    p.add_argument("--invalid", type=int, default=200)
    args = p.parse_args()
    generate(args.output_dir, args.valid, args.invalid)


if __name__ == "__main__":
    main()
