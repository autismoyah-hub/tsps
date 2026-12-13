"""Prepare anonymous, native-size first impressions. Keep IDs and evidence off reader cards."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import secrets

from .quality_lab import _index, _text
from .registry import inspect_domain


_FILE = {"type": "string", "minLength": 1}
_HASH = {"type": "string", "pattern": "^[0-9a-f]{64}$"}


def _tool(name, description, **fields):
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "additionalProperties": False,
                            "properties": fields, "required": list(fields)}}


PREPARE = _tool("prepare_first_look",
                "Make neutral PNG viewing folders from registered local images. One view per subject "
                "family per reader. Keep the private key outside the reading rooms. See QUALITY.md.",
                plan_file=_FILE, out_dir=_FILE)
AUDIT = _tool("audit_first_look",
              "Check frozen spontaneous observations and independently coded evidence against anonymous "
              "images. Separate recognition from detail visibility. No art grade. See QUALITY.md.",
              key_file=_FILE, key_sha256=_HASH, reads_file=_FILE, reads_sha256=_HASH, codes_file=_FILE)

_PROMPT = ("View each file once at its original size without looking up the subject. "
           "What did you see first? What is it, what appears to be happening and what visible details "
           "support that impression? Say when unsure. Use your own words. Record a JSON array of "
           "objects with id (filename without .png), sha256 (exact PNG digest) and text (your first "
           "impression). Freeze the original file before opening any brief or comparison.\n")


def _digest(data):
    return sha256(data).hexdigest()


def _freeze(path, data):
    with path.open("xb") as out:
        out.write(data)
    return _digest(data)


def _checked(path, digest):
    data = Path(path).read_bytes()
    if _digest(data) != digest:
        raise ValueError("File differs from the registered digest")
    return data


def _opaque(raw):
    from PIL import Image

    with Image.open(BytesIO(raw)) as src:
        if src.format != "PNG" or src.n_frames != 1 or src.mode not in ("RGB", "RGBA"):
            raise ValueError("Use single native RGB or opaque RGBA PNGs")
        if src.convert("RGBA").getchannel("A").getextrema()[0] != 255:
            raise ValueError("Composite transparency on the native background first")
        # Recreate from raw samples. Do not copy EXIF, source paths, comments or other metadata.
        rgb = src.convert("RGB")
        clean = Image.frombytes("RGB", src.size, rgb.tobytes())
        output = BytesIO()
        clean.save(output, format="PNG")
        return output.getvalue(), src.size


def prepare_first_look(plan_file, out_dir):
    """Balance each family across rooms without showing variants to one observer."""
    plan_path = Path(plan_file).resolve()
    raw = plan_path.read_bytes()
    plan = json.loads(raw)
    count = plan["readers"]
    cases = _index(plan["cases"])
    if not cases or type(count) is not int or count < 1:
        raise ValueError("Need registered subjects and a positive integer reader count")
    families, shape, pixels, names = defaultdict(list), {}, {}, {}
    for name, case in cases.items():
        family = _text(case["family"]).casefold()
        domain = _text(case["domain_id"])
        if not domain.isidentifier():
            raise ValueError("Invalid domain")
        inspect_domain(domain)
        for key in ("identity", "detail", "condition"):
            _text(case[key])
        source = plan_path.parent / _text(case["file"])
        data, size = _opaque(_checked(source, case["sha256"]))
        if shape.setdefault(family, size) != size:
            raise ValueError("Match field sizes within each family before registration")
        if names.setdefault(_digest(data), family) != family:
            raise ValueError("Identical pictures assigned to separate families")
        pixels[name] = data
        families[family].append(name)
    if any(len(group) > count for group in families.values()):
        raise ValueError("Assign at least one fresh reader to every variant in the largest family")

    rng = secrets.SystemRandom()
    rooms = [[] for _ in range(count)]
    for group in families.values():
        rng.shuffle(group)
        order = list(range(count))
        rng.shuffle(order)
        for n, idx in enumerate(order):
            rooms[idx].append(group[n % len(group)])

    root = Path(out_dir).resolve()
    root.mkdir(parents=True, exist_ok=False)
    key = dict(plan_sha256=_digest(raw), cases=plan["cases"], assignments=[])
    prompt_sha = _digest(_PROMPT.encode())
    for i, room in enumerate(rooms):
        # Randomize write order too. No labels or source filenames in this directory.
        rng.shuffle(room)
        folder = root / f"room-{i+1}"
        folder.mkdir()
        _freeze(folder/"READ.txt", _PROMPT.encode())
        for case_id in room:
            anon = secrets.token_hex(16)
            digest = _freeze(folder/(anon+".png"), pixels[case_id])
            key["assignments"].append(dict(id=anon, room=folder.name, case=case_id, sha256=digest))
    key["prompt_sha256"] = prompt_sha
    private = root / "private-key.json"
    lock = _freeze(private, json.dumps(key, indent=2).encode())
    return dict(key_file=str(private), key_sha256=lock, plan_sha256=key["plan_sha256"],
                rooms=count, families=len(families), assignments=len(key["assignments"]),
                next="Keep the key private. Give only one room to each new reader without the brief. "
                     "Preserve all original answers and freeze the pooled JSON before coding.")


def _decision(read, note):
    if not read:
        return "missing", "missing"
    text = _text(read.get("text"))
    if not note:
        return "uncoded", "uncoded"
    if note["text_sha256"] != _digest(text.encode("utf8")):
        raise ValueError("Coding belongs to another response")
    result = []
    for field, allowed in (("identity", {"clear", "guess", "different", "unknown"}),
                           ("detail", {"clear", "different", "unknown"})):
        label = note[field]
        if label not in allowed:
            raise ValueError(f"Unexpected {field} code")
        if label != "unknown" and _text(note.get(field+"_quote")) not in text:
            raise ValueError(f"Quote the exact observation for {field}")
        result.append(label)
    return tuple(result)

def audit_first_look(key_file, key_sha256, reads_file, reads_sha256, codes_file):
    """Keep omissions in each denominator. Never convert a feature count into recognition."""
    path = Path(key_file).resolve()
    key = json.loads(_checked(path, key_sha256))
    assignments = _index(key["assignments"])
    cases = _index(key["cases"])
    reads = _index(json.loads(_checked(reads_file, reads_sha256)))
    codes_raw = Path(codes_file).read_bytes()
    audit = json.loads(codes_raw)
    if audit["reads_sha256"] != reads_sha256 or audit["key_sha256"] != key_sha256:
        raise ValueError("Use the same sealed evidence for coding")
    notes = _index(audit["codes"])
    if set(reads) - set(assignments) or set(notes) - set(reads):
        raise ValueError("Unexpected observations or coding")
    totals = {k: dict(family=c["family"], condition=c["condition"], expected_identity=c["identity"],
                      expected_detail=c["detail"], assigned=0, identity=Counter(), detail=Counter(),
                      detail_without_clear_identity=[]) for k, c in cases.items()}
    expected = defaultdict(set)
    rows = []
    for anon, slot in assignments.items():
        if (len(anon) != 32 or any(c not in "0123456789abcdef" for c in anon)
                or not slot["room"].startswith("room-") or not slot["room"][5:].isdigit()):
            raise ValueError("Invalid assignment")
        folder = path.parent / slot["room"]
        name = anon + ".png"
        expected[folder].add(name)
        _checked(folder/name, slot["sha256"])
        read = reads.get(anon)
        if read and read["sha256"] != slot["sha256"]:
            raise ValueError("Observation names a different image")
        identity, detail = _decision(read, notes.get(anon))
        stats = totals[slot["case"]]
        stats["assigned"] += 1
        stats["identity"][identity] += 1
        stats["detail"][detail] += 1
        if detail == "clear" and identity != "clear":
            stats["detail_without_clear_identity"].append(anon)
        rows.append(dict(id=anon, case=slot["case"], identity=identity, detail=detail))
    for folder, files in expected.items():
        if {p.name for p in folder.iterdir()} != files | {"READ.txt"}:
            raise ValueError("Check unexpected or missing reader material")
        _checked(folder / "READ.txt", key["prompt_sha256"])
    return dict(key_sha256=key_sha256, reads_sha256=reads_sha256, codes_sha256=_digest(codes_raw),
                assignments=len(assignments), observations=len(reads), coded=len(notes),
                by_case=totals, rows=rows,
                scope="Counts describe these pictures. An independent person must check coding, "
                      "equal conditions, content, prior exposure and timing. Correlated variants "
                      "are one family. No art grade or proof of in-game performance.")
