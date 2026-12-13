"""Evaluate a critic against a predeclared defect key. No art grades."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from .registry import inspect_domain

_PATH = {"type": "string", "minLength": 1}
QUALITY_TOOL = {
    "name": "evaluate_quality_experiment",
    "description": "After independent blind reads, score a critic's paired fault locations, order flips and false edits. Supply the frozen key, its prior SHA-256 and separate read log. See QUALITY.md for JSON format. Never grades art.",
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "properties": {"key_file": _PATH, "key_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                       "reads_file": _PATH},
        "required": ["key_file", "key_sha256", "reads_file"],
    },
}


def _text(x):
    if not isinstance(x, str) or not x.strip() or x != x.strip():
        raise ValueError("Use nonempty exact identifiers")
    return x


def _array(x):
    if not isinstance(x, list):
        raise ValueError("Expected a JSON array")
    return x


def _index(rows):
    indexed = {}
    for row in _array(rows):
        if not isinstance(row, dict):
            raise ValueError("Expected a JSON object for every case")
        key = _text(row.get("id"))
        if key in indexed:
            raise ValueError(f"Duplicate case {key}")
        indexed[key] = row
    return indexed


def _rate(hits, total):
    return {"count": hits, "total": total, "rate": hits / total if total else None}


def _interval(families):
    # Resample whole families, keeping correlated cases and both orientations together.
    if len(families) < 2:
        return None
    sample = list(families.values())
    rng = Random(173)
    rates = []
    for _ in range(2000):
        draw = rng.choices(sample, k=len(sample))
        rates.append(sum(h for h, n in draw) / sum(n for h, n in draw))
    rates.sort()
    return [rates[49], rates[1949]]


def _read(row, order):
    pick = row.get(order)
    if pick is None:
        return None, None
    if not isinstance(pick, dict) or pick.get("fault") not in ("left", "right", "neither", "unsure"):
        raise ValueError("A read needs fault left, right, neither or unsure")
    value = pick["fault"]
    if value == "unsure":
        return None, None
    if value == "neither":
        return "neither", None
    original_left = (value == "left") == (order == "ab")
    location = pick.get("location")
    return ("a" if original_left else "b"), (_text(location) if location is not None else None)


def evaluate_quality_experiment(key_file, key_sha256, reads_file):
    raw = Path(key_file).read_bytes()
    if sha256(raw).hexdigest() != key_sha256:
        raise ValueError("The key differs from the registered digest")
    results = Path(reads_file).read_bytes()
    key, reads = json.loads(raw), json.loads(results)
    domain = _text(key["domain_id"])
    if not domain.isidentifier():
        raise ValueError("Invalid domain")
    inspect_domain(domain)
    if reads["key_sha256"] != key_sha256:
        raise ValueError("Read log names another key")
    train = {_text(x).casefold() for x in _array(key["development_families"])}
    cases, log = _index(key["cases"]), _index(reads["reads"])
    if not cases or set(log) - set(cases):
        raise ValueError("Need registered cases and no unregistered reads")
    for row in log.values():
        if set(row) - {"id", "ab", "ba"}:
            raise ValueError("Use only id, ab and ba in a read pair")
    counts = Counter()
    faults = defaultdict(Counter)
    families = defaultdict(lambda: [0, 0])
    issues = []
    for name, case in cases.items():
        family = _text(case["family"]).casefold()
        if family in train:
            raise ValueError("Development family in test data")
        expected = case["fault"]
        if expected not in ("a", "b", "neither"):
            raise ValueError("Key fault must be a, b or neither")
        label = _text(case["kind"])
        row = log.get(name, {})
        a, la = _read(row, "ab")
        b, lb = _read(row, "ba")
        paired = a is not None and b is not None
        stable = paired and a == b
        counts["paired"] += paired
        counts["stable"] += stable
        if expected == "neither":
            counts["controls"] += 1
            # Even one unnecessary edit proposal matters, including on a split.
            edit = any(x in ("a", "b") for x in (a, b))
            counts["false_edits"] += edit
            ok = stable and not edit
        else:
            aim = _text(case["location"])
            direction = stable and a == expected
            ok = direction and la == lb == aim
            counts["defects"] += 1
            counts["direction"] += direction
            counts["located"] += ok
            families[family][0] += ok
            families[family][1] += 1
            faults[label]["located"] += ok
            faults[label]["total"] += 1
        if not ok:
            reason = ("missing_or_uncertain" if not paired else "order_flip" if not stable
                      else "false_edit" if expected == "neither" else "wrong_side" if a != expected
                      else "wrong_location")
            issues.append({"id": name, "reason": reason})
    total, n = len(cases), counts["defects"]
    return {
        "scope": "Critic calibration only. Verify blind collection, family lineage and repair transfer separately.",
        "domain_id": domain, "key_sha256": key_sha256, "reads_sha256": sha256(results).hexdigest(),
        "defect_families": len(families), "paired_coverage": _rate(counts["paired"], total),
        "order_agreement": _rate(counts["stable"], total),
        "direction": _rate(counts["direction"], n), "joint_localization": _rate(counts["located"], n),
        "localization_family_bootstrap_95": _interval(families),
        "false_edits": _rate(counts["false_edits"], counts["controls"]),
        "by_kind": {k: _rate(v["located"], v["total"]) for k, v in faults.items()},
        "issue_count": len(issues), "first_issues": issues[:30],
    }
