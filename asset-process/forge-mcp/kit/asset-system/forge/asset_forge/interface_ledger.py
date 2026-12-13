"""Typed in-memory counters, guards and one-use commit buttons for TSPS 242."""
import re
from string import Template

from .interface_values import _integer


def check(value, field):
    if field["type"] == "bool":
        if type(value) is not bool:
            raise ValueError("Expected boolean")
    else:
        _integer(value, field["min"], field["max"])
    return value


def prepare(spec, data, key_of, folder=None):
    cfg = spec["ledger"]
    if not isinstance(cfg, dict) or set(cfg) - {"shared", "balances", "scarcity"} != {"fields", "rules", "labels", "changed", "tickets"}:
        raise ValueError("Ledger needs fields, rules, labels, changed and tickets")
    if type(cfg.get("shared", False)) is not bool:
        raise ValueError("shared must be a boolean")
    fields = cfg["fields"]
    if not 1 <= len(fields) <= 32 or cfg["changed"] not in data["story"]:
        raise ValueError("Declare 1..32 fields and a recovery mode")
    if any(s.get("save") for s in data["story"].values()):
        raise ValueError("Ledger uses player memory only")
    for k, f in fields.items():
        key_of(k)
        if k == "constructor" or f["scope"] not in ("draft", "resource"):
            raise ValueError("Reserved field or invalid scope")
        keys = {"type", "scope", "initial"}
        if f["type"] == "int":
            keys.update(("min", "max"))
            _integer(f["min"], -999999, 999999)
            _integer(f["max"], f["min"], 999999)
        if set(f) != keys or f["type"] not in ("int", "bool"):
            raise ValueError("Invalid ledger field")
        check(f["initial"], f)

    def operand(v):
        if isinstance(v, str) and v in fields:
            return fields[v]["type"]
        if type(v) is bool:
            return "bool"
        _integer(v, -999999, 999999)
        return "int"

    def term(value):
        if isinstance(value, list):
            a, op, b = value
            if op not in ("+", "-") or operand(a) != "int" or operand(b) != "int":
                raise ValueError("Expected integer arithmetic")
            return "int"
        return operand(value)

    # A guarded face must never flash as active before the first host packet.
    for faces in data["controls"].values():
        for face in faces.values():
            for label in face["show"]:
                data["nodes"][data["components"][label]].update(hidden=True, isHidden=True, cachedHidden=True)
    ticket_count = _integer(cfg["tickets"], 1, 256)
    pools = {}
    arithmetic = False
    for control, rule in cfg["rules"].items():
        if control == "close" or control not in data["controls"] or set(rule) != {"when", "set"}:
            raise ValueError("Invalid rule or guarded exit")
        for left, op, right in rule["when"]:
            arithmetic |= isinstance(left, list) or isinstance(right, list)
            kind = term(left)
            if (kind != term(right) or op not in ("==", "!=", "<", "<=", ">", ">=")
                    or (kind == "bool" and op not in ("==", "!="))):
                raise ValueError("Invalid guard")
        commit = False
        for key, expr in rule["set"].items():
            kind = term(expr)
            if key not in fields or kind != fields[key]["type"]:
                raise ValueError("Invalid assignment")
            commit |= fields[key]["scope"] == "resource"
        actions = [face["action"] for face in data["controls"][control].values() if "action" in face]
        if rule["set"] and not actions:
            raise ValueError("Updates need an action")
        if commit:
            if len(actions) * (ticket_count - 1) + len(data["nodes"]) > 2001:
                raise ValueError("Too many tickets")
            for key in actions:
                n = data["nodes"][data["components"][key]]
                pool = pools[key] = [key]
                for _ in range(ticket_count - 1):
                    index = len(data["nodes"])
                    label = "ticket_" + str(index)
                    if index > 2000 or label in data["components"]:
                        raise ValueError("Too many tickets or key collision")
                    data["nodes"].append(dict(n, key=label, hidden=True, isHidden=True, cachedHidden=True))
                    data["components"][label] = index
                    pool.append(label)
    for key, text in cfg["labels"].items():
        if key not in {r["key"] for r in spec["nodes"] if r["kind"] == "text"}:
            raise ValueError("Bind a static text node")
        if not isinstance(text, str) or not text or not text.isascii() or not text.isprintable() or len(text) > 128 or set("<>") & set(text):
            raise ValueError("Expected a short plain template")
        clean = re.sub(r"\{([a-z][a-z0-9_]*)\}", lambda m: "" if m[1] in fields else "{", text)
        if set("{}") & set(clean):
            raise ValueError("Invalid field placeholder")
    data.update(ledger=cfg, tickets=pools)
    from .interface_scarcity import configure, hooks
    configure(data, key_of, spec.get("font_metrics", {}), folder)
    # Preserve the native payload of existing scalar-only ledgers.
    plugin = PLUGIN.substitute(SHARED if cfg.get("shared") else PERSONAL, **hooks(cfg, LEGACY_CHECK))
    if arithmetic:
        return plugin.replace("const a=get(left),b=get(right);", ARITHMETIC)
    return plugin


def project(data, mode, snapshot):
    cfg = data["ledger"]
    fields = cfg["fields"]
    values = {k: f["initial"] for k, f in fields.items()}
    remaining = None
    if "scarcity" in cfg and isinstance(snapshot, dict) and isinstance(snapshot.get("values"), dict):
        remaining = snapshot.get("remaining")
        if remaining is None:
            raise ValueError("Expected remaining counts before presentation")
        snapshot = snapshot["values"]
    if snapshot is not None:
        if set(snapshot) != set(fields):
            raise ValueError("Supply every field")
        values = {k: check(v, fields[k]) for k, v in snapshot.items()}
    def get(x):
        return values.get(x, x)
    def term(expr):
        if not isinstance(expr, list):
            return get(expr)
        a, op, b = expr
        return get(a) + (1 if op == "+" else -1) * get(b)

    def test(left, op, right):
        a, b = term(left), term(right)
        return {"==": a == b, "!=": a != b, ">": a > b, "<": a < b,
                ">=": a >= b, "<=": a <= b}[op]
    for key, template in cfg["labels"].items():
        data["nodes"][data["components"][key]]["text"] = re.sub(
            r"\{(\w+)\}", lambda m: str(values[m[1]]).lower(), template)
    if "scarcity" in cfg or "balances" in cfg:
        from .interface_scarcity import select
        select(data, mode, values, remaining, test, term, check)
        return
    for key, rule in cfg["rules"].items():
        try:
            enabled = all(test(*cond) for cond in rule["when"])
            for k, expr in rule["set"].items():
                check(term(expr), fields[k])
        except ValueError:
            enabled = False
        if not enabled:
            data["controls"][key][mode] = {"show": []}



def project_visit(data, mode, snapshot, spent):
    """Validate host-reported packed IDs against an independent projection."""
    project(data, mode, snapshot if "scarcity" in data["ledger"] else snapshot["values"])
    actions = {}
    for uid, key in snapshot["actions"]:
        if type(uid) is not int or uid >> 16 != data["group"] or key in actions:
            raise ValueError("Invalid or duplicate host action")
        actions[key] = uid & 65535
    for key, faces in data["controls"].items():
        face = faces[mode]
        label = face.get("action")
        if not label:
            continue
        index = actions.pop(key, None)
        pool = data["tickets"].get(label)
        if index is None or index >= len(data["nodes"]):
            raise ValueError("Missing or invalid host action")
        observed = data["nodes"][index]["key"]
        if pool:
            if observed not in pool or index in spent:
                raise ValueError("Foreign or replayed ticket")
            if "scarcity" in data["ledger"] and observed != pool[-snapshot["remaining"][label]]:
                raise ValueError("Ticket disagrees with remaining count")
            spent.add(index)
            face["show"][face["show"].index(label)] = observed
            face["action"] = observed
        elif observed != label:
            raise ValueError("Wrong host action")
    if actions:
        raise ValueError("Unavailable action offered")


ARITHMETIC = """const term=x=>Array.isArray(x)?get(x[0])+(x[1]==="+"?1:-1)*get(x[2]):get(x);
    const a=term(left),b=term(right);"""


# Keep the legacy host payload identical for panels that use private state.
PERSONAL = dict(
    state="""function state(player){
  if(!players.has(player))players.set(player,{values:defaults("resource"),version:0,used:new Map()});
  return players.get(player);
}""",
    stop="", subscribe="", commit="s.version++;",
    replace='s.version++;\n  if(current(player,s))enter(player,s,cfg.changed,defaults("draft"));',
)

# Only the resource record belongs to the plugin. Drafts, offered actions,
# timeouts and spent components always belong to the individual viewer.
SHARED = dict(
    state="""const shared={values:defaults("resource"),version:0};
const watching=new Set();
const cleanup=new FinalizationRegistry(ref=>watching.delete(ref));
function state(player){
  if(!players.has(player)){
    const ref=new WeakRef(player);
    cleanup.register(player,ref);
    players.set(player,{
      ref, used:new Map(),
      get values(){return shared.values},
      set values(v){shared.values=v},
      get version(){return shared.version}
    });
  }
  return players.get(player);
}
function publish(writer){
  shared.version++;
  // Repainting a view unsubscribes it and subscribes it again.
  for(const ref of [...watching]){
    const p=ref.deref();
    if(!p){watching.delete(ref);continue}
    if(p===writer)continue;
    const other=players.get(p);
    try{
      if(current(p,other))enter(p,other,cfg.changed,defaults("draft"));
    }catch(err){
      stop(other);
      console.warn("FORGE_UI_REFRESH_FAILED",group);
    }
  }
}""",
    stop="watching.delete(s.ref);\n  ",
    subscribe="watching.add(s.ref);\n  ",
    commit='if(Object.keys(updates).some(k=>cfg.fields[k].scope==="resource"))publish(player);',
    replace="publish(null);",
)


LEGACY_CHECK = """  if(version!==s.version||!values||typeof values!=="object"||Array.isArray(values)||
     Object.keys(values).length!==Object.keys(s.values).length)return false;
  for(const k of Object.keys(s.values))if(!Object.hasOwn(values,k)||!valid(cfg.fields[k],values[k]))return false;
"""


PLUGIN = Template(r"""
"use strict";
const ui=require("./NAME.widgets.cjs"), {uid,group}=ui;
const data=require("./NAME.widgets.json"), {ledger:cfg,story,tickets}=data;
const players=new WeakMap();
const all=new Set(Object.values(data.controls).flatMap(c=>Object.values(c).flatMap(f=>f.show)));
for(const k of Object.values(tickets).flat())all.add(k);
const ids=data.nodes.filter(n=>n.actions).map(n=>uid(n.key));
const defaults=scope=>Object.fromEntries(Object.entries(cfg.fields).filter(([,f])=>f.scope===scope).map(([k,f])=>[k,f.initial]));
const valid=(f,v)=>f.type==="bool"?typeof v==="boolean":Number.isSafeInteger(v)&&v>=f.min&&v<=f.max;
${state}${helpers}
function proposal(values,key){
  const rule=Object.hasOwn(cfg.rules,key)?cfg.rules[key]:null;
  if(!rule)return {};
  const get=x=>typeof x==="string"?values[x]:x;
  for(const [left,op,right] of rule.when){
    const a=get(left),b=get(right);
    if(!({"==":a===b,"!=":a!==b,"<":a<b,">":a>b,"<=":a<=b,">=":a>=b})[op])return null;
  }
  const result={};
  for(const [k,e] of Object.entries(rule.set)){
    const v=Array.isArray(e)?get(e[0])+(e[1]==="+"?1:-1)*get(e[2]):get(e);
    if(!valid(cfg.fields[k],v))return null;
    result[k]=v;
  }
  ${validate_result}return result;
}
function stop(s){
  if(s.view)clearTimeout(s.view.timer);
  ${stop}s.view=null;
}
function current(player,s){
  if(player.getInterfaceId()!==group)stop(s);
  return s.view;
}
function enter(player,s,mode,draft){
  const prior=s.view;
  stop(s);
  const values={...s.values,...draft}, active=new Set(), actions=new Map();
  ${inventory}const sender=player.getPacketSender();
  for(const [key,faces] of Object.entries(data.controls)){
    const face=faces[mode];
    ${availability}
    const pool=tickets[face.action];
    const action=pool?pool[s.used.get(face.action)||0]:face.action;
    if(pool&&!action){
      // Never recycle an old commit component within this player object.
      console.warn("FORGE_UI_TICKET_LIMIT",group,key);
      continue;
    }
    if(pool)s.used.set(face.action,(s.used.get(face.action)||0)+1);
    for(const k of face.show)active.add(k===face.action?action:k);
    if(action)actions.set(uid(action),key);
  }
  for(const k of prior?.active||all)if(!active.has(k))sender.sendInterfaceDisplayState(uid(k),true);
  for(const [k,t] of Object.entries(cfg.labels)){
    sender.sendString(t.replace(/\{(\w+)\}/g,(_,field)=>String(values[field])),uid(k));
  }
  for(const k of active)if(!prior?.active.has(k))sender.sendInterfaceDisplayState(uid(k),false);
  ${subscribe}const view=s.view={active,actions,draft,mode,version:s.version${view_counts}};
  if(process.env.FORGE_UI_TRACE==="1")console.log("FORGE_UI",group,mode,JSON.stringify({values,version:s.version,actions:[...actions]${view_counts}}));
  if(story[mode].after){
    const [delay,next]=story[mode].after;
    view.deadline=performance.now()+delay;
    function expire(){
      if(current(player,s)!==view)return;
      const left=view.deadline-performance.now();
      if(left>0)view.timer=setTimeout(expire,Math.ceil(left));
      else enter(player,s,next,defaults("draft"));
    }
    view.timer=setTimeout(expire,delay);
  }
}
function open({player}){
  const s=state(player);
  stop(s);
  player.setInterfaceId(group);
  player.getPacketSender().sendSubInterface((161<<16)|16,group,0);
  enter(player,s,data.modes[0],defaults("draft"));
  return true;
}
function click({player,buttonId}){
  const s=state(player),v=current(player,s);
  if(!v)return true;
  if(v.deadline!==undefined&&performance.now()>=v.deadline){
    enter(player,s,story[v.mode].after[1],defaults("draft"));
    return true;
  }
  const key=v.actions.get(buttonId);
  if(!key||v.version!==s.version)return true;
  const dest=story[v.mode].on[key];
  if(dest==="@close"){
    stop(s);
    player.getPacketSender().closeInterface(group);
    return true;
  }
  const updates=proposal({...s.values,...v.draft},key);
  if(!updates)return true;
  const draft={...v.draft};
  for(const [k,value] of Object.entries(updates)){
    if(cfg.fields[k].scope==="resource")s.values[k]=value;
    else draft[k]=value;
  }
  ${commit}
  enter(player,s,dest,draft);
  return true;
}
function snapshot(player){
  const s=state(player);
  return {version:s.version,values:{...s.values}};
}
function replace(player,version,values){
  const s=state(player);
${replace_check}  s.values={...values};
  ${replace}
  return true;
}
module.exports={name:"NAME",description:"Native ledger",snapshot,replace,${exports}register(api){
  ui.register(api);
  api.registerCommand("NAME",open,api.core.PlayerRights.OWNER,"Open NAME");
  api.onInterfaceActionButton(ids,click);
}};
""")
