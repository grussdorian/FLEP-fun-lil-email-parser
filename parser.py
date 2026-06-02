import re
from typing import Iterable, List, Dict, Any, Set

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def parse_email(email: str) -> List[str]:
    if not isinstance(email, str):
        raise TypeError("email must be a string")
    email = email.strip()
    if not EMAIL_RE.match(email):
        raise ValueError(f"Invalid email format: {email}")
    local, domain = email.split("@", 1)
    return [local, domain]


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.casefold())


def find_matches(parsed_email: List[str], known_entities: Iterable[str],
                 min_partial_len: int = 3) -> List[Dict[str, Any]]:
    """Match local part against known entities: exact, prefix, suffix,
    substring, partial_prefix, partial_suffix."""
    local_norm = normalize(parsed_email[0])
    matches = []
    seen: Set[str] = set()

    for entity in known_entities:
        e_str = str(entity)
        e_norm = normalize(e_str)
        if not e_norm or e_norm in seen:
            continue

        types = []
        if local_norm == e_norm:
            types.append("exact")
        if local_norm.startswith(e_norm) and local_norm != e_norm:
            types.append("prefix")
        if local_norm.endswith(e_norm) and local_norm != e_norm:
            types.append("suffix")
        if (e_norm in local_norm
                and e_norm not in (local_norm[:len(e_norm)],
                                   local_norm[-len(e_norm):])):
            types.append("substring")

        if not types:
            n = min(len(local_norm), len(e_norm))
            for k in range(n, min_partial_len - 1, -1):
                if local_norm[:k] == e_norm[:k] and k >= min_partial_len:
                    types.append(f"partial_prefix_{k}")
                    break
                if local_norm[-k:] == e_norm[-k:] and k >= min_partial_len:
                    types.append(f"partial_suffix_{k}")
                    break

        if types:
            matches.append({"entity": e_str, "match_types": types})
            seen.add(e_norm)

    return matches


def parse_and_match(email: str, known_entities: Iterable[str]) -> Dict[str, Any]:
    parsed = parse_email(email)
    m = find_matches(parsed, known_entities)
    return {"parsed_email": parsed, "matches": m, "has_matches": bool(m)}


if __name__ == "__main__":
    r = parse_and_match("something@example.com",
                        {"some", "thing", "somethingxyz"})
    print(r)
