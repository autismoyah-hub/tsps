"""Optional one-step review gates and exact linear resource constraints."""
from .interface_values import _integer
from .interface_controls import _label


def violation(cfg, values):
    for name, (weights, op, limit) in cfg.get("balances", {}).items():
        total = sum(values[k] * weight for k, weight in weights.items())
        if not {"==": total == limit, "<=": total <= limit, ">=": total >= limit}[op]:
            return f"{name}: got {total}, expected {op} {limit}"


def configure(data, key_of, metrics, folder):
    from .interface_ledger import check
    cfg = data["ledger"]
    fields = cfg["fields"]
    balances = cfg.get("balances", {})
    if not isinstance(balances, dict) or len(balances) > 32:
        raise ValueError("Expected up to 32 named balances")
    for name, rule in balances.items():
        key_of(name)
        if not isinstance(rule, list) or len(rule) != 3:
            raise ValueError(f"{name}: expected [weights, comparison, total]")
        weights, op, limit = rule
        if not isinstance(weights, dict) or not weights or op not in ("==", ">=", "<="):
            raise ValueError(f"{name}: use nonempty weights and ==, >= or <=")
        _integer(limit, -999999, 999999)
        for k, weight in weights.items():
            f = fields.get(k)
            if not f or f["type"] != "int" or f["scope"] != "resource":
                raise ValueError(f"{name}: {k} must be an integer resource")
            # Even 32 maximum products sum to less than 2**53.
            if not _integer(weight, -999999, 999999):
                raise ValueError(f"{name}: omit zero weights")
    error = violation(cfg, {k: f["initial"] for k, f in fields.items()})
    if error:
        raise ValueError("Initial resources: " + error)
    if "scarcity" not in cfg:
        return
    policy = cfg["scarcity"]
    if not isinstance(policy, dict) or set(policy) != {"reviews", "spent", "blocked"}:
        raise ValueError("scarcity needs reviews, spent and blocked")
    reviews = policy["reviews"]
    story = data["story"]
    if not isinstance(reviews, dict) or set(reviews) - set(story):
        raise ValueError("Map review modes to their writing control")
    automatic = {data["modes"][0], cfg["changed"]}
    automatic.update(s["after"][1] for s in story.values() if "after" in s)
    for mode, writer in reviews.items():
        edges = story[mode]["on"]
        if (mode in automatic or not isinstance(writer, str) or writer in ("close", "back")
                or set(edges) != {writer, "back", "close"}
                or any(t in reviews for t in edges.values())
                or edges[writer] == "@close" or edges["back"] == "@close"
                or cfg["rules"].get("back", {}).get("when")
                or data["controls"]["back"][mode]["action"] in data["tickets"]
                or data["controls"][writer][mode]["action"] not in data["tickets"]):
            raise ValueError(f"{mode}: use an explicit review with one writer, free back and close")
        for k, expr in cfg["rules"].get("back", {}).get("set", {}).items():
            if isinstance(expr, (list, str)):
                raise ValueError(f"{mode}: reset back drafts to constants")
            check(expr, fields[k])
    # Reuse one hidden non-action widget per reason and control, even across modes.
    for reason in ("spent", "blocked"):
        _label(policy[reason], reason)
    for key, faces in data["controls"].items():
        cache = {}
        for mode, face in faces.items():
            action = face.get("action")
            if not action:
                continue
            dest = story[mode]["on"][key]
            if dest in reviews:
                if action in data["tickets"]:
                    raise ValueError(f"{mode}/{key}: review entry may only change drafts")
                face["review"] = reviews[dest]
            elif action not in data["tickets"]:
                continue
            elif dest == "@close":
                raise ValueError(f"{mode}/{key}: writer must enter a mode")
            for reason in (("spent", "blocked") if dest in reviews else ("spent",)):
                if reason not in cache:
                    index = len(data["nodes"])
                    label = "reason_" + str(index)
                    if index > 2000 or label in data["components"]:
                        raise ValueError("Too many fallback widgets or key collision")
                    n = data["nodes"][data["components"][action]].copy()
                    metric = metrics.get(str(n["fontId"]))
                    if metric:
                        advance = (folder / metric).read_bytes()
                        width = sum(advance[b] for b in policy[reason].encode("ascii"))
                        if width > n["rawWidth"]:
                            raise ValueError(f"{key}/{reason} needs {width}px, has {n['rawWidth']}px")
                    for field in ("actions", "flags", "mouseOverColor", "text2"):
                        n.pop(field, None)
                    n.update(key=label, text=policy[reason], textColor=0xffae73)
                    data["nodes"].append(n)
                    data["components"][label] = index
                    cache[reason] = label
                face[reason] = cache[reason]


def select(data, mode, values, remaining, test, term, check):
    cfg = data["ledger"]
    error = violation(cfg, values)
    if error:
        raise ValueError("Snapshot: " + error)
    pools = data["tickets"]
    if remaining is None:
        remaining = {k: len(pool) for k, pool in pools.items()}
    if not isinstance(remaining, dict) or set(remaining) != set(pools):
        raise ValueError("Supply remaining counts for every writing face")
    for k, count in remaining.items():
        _integer(count, 0, len(pools[k]))

    def propose(key):
        rule = cfg["rules"].get(key, {"when": [], "set": {}})
        if not all(test(*cond) for cond in rule["when"]):
            return None
        try:
            changes = {k: check(term(expr), cfg["fields"][k]) for k, expr in rule["set"].items()}
        except ValueError:
            return None
        return None if violation(cfg, values | changes) else changes

    for key, faces in data["controls"].items():
        face = faces[mode]
        updates = propose(key)
        if updates is None:
            faces[mode] = {"show": []}
            continue
        if "spent" not in face:
            continue
        reason = None
        if "review" in face:
            target = data["story"][mode]["on"][key]
            writer = face["review"]
            label = data["controls"][writer][target]["action"]
            original = values.copy()
            values.update(updates)
            try:
                if propose(writer) is None:
                    reason = "blocked"
            finally:
                values.update(original)
        else:
            label = face["action"]
        if not remaining[label]:
            reason = "spent"
        if reason:
            faces[mode] = {"show": [face[reason]]}


def hooks(cfg, legacy_check):
    parts = dict(helpers="", validate_result="", inventory="", view_counts="",
                 availability="if(!proposal(values,key))continue;", replace_check=legacy_check, exports="")
    if "balances" in cfg or "scarcity" in cfg:
        parts.update(helpers=CHECKS, validate_result=VALIDATE,
                     replace_check=CHECK_REPLACEMENT,
                     exports="diagnose,")
    if "scarcity" in cfg:
        parts["helpers"] += VIEW
        parts.update(inventory='const remaining=Object.fromEntries(Object.entries(tickets).map(([k,p])=>[k,p.length-(s.used.get(k)||0)]));\n  ',
                     view_counts=",remaining", availability=AVAILABLE, exports="diagnose,visit,")
    return parts


CHECKS = """
function issue(values){
  for(const [name,[weights,op,limit]] of Object.entries(cfg.balances||{})){
    const total=Object.entries(weights).reduce((n,[k,w])=>n+w*values[k],0);
    if(!({"==":total===limit,"<=":total<=limit,">=":total>=limit})[op])
      return name+": got "+total+", expected "+op+" "+limit;
  }
  return null;
}
function diagnose(player,version,values){
  const s=state(player);
  if(version!==s.version)return "Stale resource version";
  if(!values||typeof values!=="object"||Array.isArray(values)||
     Object.keys(values).length!==Object.keys(s.values).length)return "Expected complete resource map";
  for(const k of Object.keys(s.values))
    if(!Object.hasOwn(values,k)||!valid(cfg.fields[k],values[k]))return "Invalid resource: "+k;
  return issue(values);
}
const initialError=issue(defaults("resource"));
if(initialError)throw new Error("Initial resources: "+initialError);"""

VIEW = """
function visit(player){
  const s=state(player),v=current(player,s);
  if(!v)return null;
  return {mode:v.mode,version:v.version,values:{...s.values,...v.draft},
          actions:[...v.actions],remaining:{...v.remaining}};
}
for(const faces of Object.values(data.controls))for(const f of Object.values(faces)){
  if(f.spent)all.add(f.spent);
  if(f.blocked)all.add(f.blocked);
}"""

AVAILABLE = """const updates=proposal(values,key);
    if(!updates)continue;
    if(face.spent){
      const target=story[mode].on[key];
      const label=face.review?data.controls[face.review][target].action:face.action;
      if(!remaining[label]){active.add(face.spent);continue}
      if(face.review&&!proposal({...values,...updates},face.review)){active.add(face.blocked);continue}
    }"""


VALIDATE = """const problem=issue({...values,...result});
  if(problem){
    if(process.env.FORGE_UI_TRACE==="1")console.warn("FORGE_UI_BALANCE",group,key,problem);
    return null;
  }
  """

CHECK_REPLACEMENT = """  if(!values||typeof values!=="object"||Array.isArray(values))return false;
  values={...values};
  if(diagnose(player,version,values))return false;
"""


def confirm_writes(spec, key_of):
    """Turn selected direct writes into drafts and explicit, one-use reviews.

    Run on the private compile copy after layout. Preserve the issuer's rule,
    Back and Close, and the original destination after committing.
    """
    from copy import deepcopy
    cfg = spec["ledger"]
    choices = cfg.pop("confirm")
    policy = cfg.get("scarcity")
    reviews = policy.get("reviews") if isinstance(policy, dict) else None
    if (not isinstance(choices, dict) or not choices or len(choices) > 32
            or not isinstance(reviews, dict)):
        raise ValueError("Give 1..32 direct controls and an existing scarcity review")
    story, rules = spec["story"], cfg.get("rules")
    if (not isinstance(story, dict) or not story or not isinstance(rules, dict)
            or not isinstance(cfg.get("fields"), dict) or set(reviews) - set(story)
            or any(not isinstance(s, dict) or not isinstance(s.get("on"), dict)
                   or any(not isinstance(t, str) or t not in story and t != "@close"
                          for t in s["on"].values()) for s in story.values())):
        raise ValueError("Start from a valid story and ledger before adding reviews")
    controls = {n["key"]: n for n in spec["nodes"] if n["kind"] == "control"}
    if any(not isinstance(n.get("faces"), dict) or set(n["faces"]) - set(story) - {"*"}
           for n in controls.values()):
        raise ValueError("Unknown face state before adding reviews")
    original = set(reviews)
    result = {}
    for key, edit in choices.items():
        if (not isinstance(edit, dict) or set(edit) !=
                {"like", "mode", "entry", "commit", "op", "labels"}):
            raise ValueError("Confirm needs like, mode, entry, commit, op and labels")
        mode, model = key_of(edit["mode"]), key_of(edit["like"])
        writer = key_of(mode + "_ok")
        if (mode in story or model not in original or writer in controls or writer in rules
                or key not in controls or key in ("back", "close") or key in reviews.values()):
            raise ValueError(f"{key}: choose a direct writer, existing review and unused mode")
        rule = rules.get(key)
        if (not isinstance(rule, dict) or set(rule) != {"set", "when"}
                or not isinstance(rule["set"], dict) or set(rule["set"]) - set(cfg["fields"])
                or not any(cfg["fields"][k].get("scope") == "resource" for k in rule["set"])):
            raise ValueError(f"{key}: expected a resource write")
        origins = [s for s in story.values() if key in s["on"]]
        targets = {s["on"][key] for s in origins}
        if len(targets) != 1 or not targets <= set(story) - set(reviews):
            raise ValueError(f"{key}: expected a single return mode")
        dest = next(iter(targets))
        template = reviews[model]
        if (not isinstance(template, str) or template not in controls or set(story[model]) != {"on"}
                or set(story[model]["on"]) != {template, "back", "close"}):
            raise ValueError("Use an untimed review with one writer, Back and Close")
        donor = controls[template]
        source = controls[key]
        x, y, w, h = source["box"]
        u, v, a, b = donor["box"]
        if (donor.get("parent", "root") != source.get("parent", "root")
                or (x < u+a and u < x+w and y < v+b and v < y+h)):
            raise ValueError("Keep the commit button clear of the entry in the same panel")

        def face(node, state):
            faces = node["faces"]
            return deepcopy(faces.get(state, faces.get("*")))

        button = face(donor, model)
        if (not isinstance(button, dict) or "op" not in button or "art" in button
                or ("sprite" in button and "plate" not in button)):
            raise ValueError("Use a text or generated plate review")
        button.update(text=_label(edit["commit"], writer), op=_label(edit["op"], writer))
        button.pop("hover_text", None)
        # Clone decorative layers but require fresh copy for the prompt.
        captions = edit["labels"]
        if (not isinstance(captions, dict) or not any(captions.values())
                or set(captions) - set(controls)):
            raise ValueError("Name the passive review captions to update")
        for k, node in controls.items():
            copy = face(node, model) if k != template else None
            if k in captions:
                if not isinstance(copy, dict) or "op" in copy or "text" not in copy:
                    raise ValueError(f"{k}: update passive review text only")
                copy = None if captions[k] is None else dict(copy, text=_label(captions[k], k))
            node["faces"][mode] = copy
        for name, state in story.items():
            if key in state["on"]:
                entry = face(source, name)
                if not isinstance(entry, dict) or "op" not in entry:
                    raise ValueError(f"{key}: missing direct button")
                entry["text"] = _label(edit["entry"], key)
                entry.pop("hover_text", None)
                source["faces"][name] = entry
                state["on"][key] = mode
        donor["faces"][mode] = button
        rules[writer] = rules[key]
        rules[key] = dict(when=deepcopy(rules[writer]["when"]), set={})
        reviews[mode] = writer
        story[mode] = dict(on={template: dest, "back": story[model]["on"]["back"], "close": "@close"})
        result[key] = dict(mode=mode, writer=writer, control=template, destination=dest)
    return result


def bind_reviews(story, state, confirmations):
    """Route a new face of the same physical control to its own validated rule."""
    for row in confirmations.values():
        mode, writer, key = row["mode"], row["writer"], row["control"]
        on = story[mode]["on"]
        on[writer] = on.pop(key)
        faces = state["controls"]
        faces[writer] = {m: {"show": []} for m in state["modes"]}
        faces[writer][mode], faces[key][mode] = faces[key][mode], {"show": []}


def automatic_writes(data):
    """Find resource buttons which may spend IDs without a deliberate visit."""
    cfg = data["ledger"]
    modes = {data["modes"][0], cfg["changed"]}
    while True:
        extra = {data["story"][m]["after"][1] for m in modes if "after" in data["story"][m]}
        if extra <= modes:
            break
        modes.update(extra)
    return {m: keys for m in sorted(modes) if (keys := [
        k for k, faces in data["controls"].items() if faces[m].get("action") in data["tickets"]
    ])}
