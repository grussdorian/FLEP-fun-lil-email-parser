import csv
import json
import os


def _load_txt(path):
    with open(path) as f:
        return [line.strip() for line in f if line.strip()]


def _load_json(path):
    with open(path) as f:
        data = json.load(f)
    if isinstance(data, list):
        return [r["email"] for r in data] if data and isinstance(data[0], dict) else data
    if isinstance(data, dict) and "email" in data:
        return [data["email"]]
    raise ValueError(f"Unsupported JSON structure in {path}")


def _load_yaml(path):
    import yaml
    with open(path) as f:
        data = yaml.safe_load(f)
    if isinstance(data, list):
        return [r["email"] for r in data] if data and isinstance(data[0], dict) else data
    raise ValueError(f"Unsupported YAML structure in {path}")


def _load_csv(path):
    with open(path, newline="") as f:
        return [row["email"] for row in csv.DictReader(f) if "email" in row]


LOADERS = {".txt": _load_txt, ".json": _load_json,
           ".yml": _load_yaml, ".yaml": _load_yaml, ".csv": _load_csv}


def load_emails(path):
    ext = os.path.splitext(path)[1].lower()
    fn = LOADERS.get(ext)
    if fn is None:
        raise ValueError(f"Unsupported format: {ext}")
    return fn(path)


def load_email_directory(dirpath):
    emails = []
    for fname in sorted(os.listdir(dirpath)):
        ext = os.path.splitext(fname)[1].lower()
        if ext in LOADERS:
            emails.extend(load_emails(os.path.join(dirpath, fname)))
    return emails
