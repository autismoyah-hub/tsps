"""Grounded service sequences with optional final inventory conversion."""
import json


def _exchange(spec):
    """Bind names as well as IDs so an incompatible host fails before consumption."""
    if not isinstance(spec, dict) or set(spec) != {"take", "give"}:
        raise ValueError("Exchange needs take and give, each with id and name")
    for item in spec.values():
        if (not isinstance(item, dict) or set(item) != {"id", "name"}
                or type(item["id"]) is not int or not 1 <= item["id"] <= 65534
                or not isinstance(item["name"], str) or item["name"] != item["name"].strip()
                or not 1 <= len(item["name"]) <= 60 or not item["name"].isascii()
                or not item["name"].isprintable() or any(c in item["name"] for c in "<>")
                or item["name"].lower() == "null"):
            raise ValueError("Supply a host item id (1..65534) and its exact plain name (1..60 characters)")
    if spec["take"]["id"] == spec["give"]["id"]:
        raise ValueError("Use two different items for a conversion")
    return spec


def effects(actions, rule):
    """Describe the emitted contract without treating the action captions as effects."""
    ordered = [s["action"] for s in rule["steps"]] if rule else []
    return dict(feedback_only=sorted(set(actions) - set(ordered)), ordered=ordered,
                progress="player_object" if rule else None,
                final_exchange=rule.get("exchange") if rule else None,
                inventory="one plain item in place on the final visit" if rule and "exchange" in rule else "unchanged",
                travel=False, live_verified=False)


def journey(scene, services, pieces, nav):
    if "journey" not in scene:
        return {}
    rule = scene["journey"]
    if (not isinstance(rule, dict) or set(rule) - {"exchange"} != {"steps", "repeat"}
            or type(rule["repeat"]) is not bool):
        raise ValueError("Give journey steps and a boolean repeat")
    names = rule["steps"]
    if (not isinstance(names, list) or not 2 <= len(names) <= 32
            or any(not isinstance(k, str) or k not in services for k in names)
            or len(set(names)) != len(names)):
        raise ValueError("Use 2..32 distinct scene actions in journey steps")
    free = {(x,y) for a,b,c,d in nav["walkable_rects"] for x in range(a,c+1) for y in range(b,d+1)}
    for k in nav["solid"]:
        for x,y,r in pieces[k]["at"]:
            w,h = pieces[k]["size"][::-1 if r % 2 else 1]
            free.difference_update((x+i,y+j) for i in range(w) for j in range(h))
    steps = []
    for k in names:
        point, piece = services[k], pieces[k]
        if point["verb"].lower() == "bank":
            raise ValueError("Bank has a built-in host fallback. Choose a journey verb")
        index = point["placement"]
        if not 0 <= index < len(piece["at"]) or not point["adjacent"] or not point["stop"]:
            raise ValueError(f"Repair the touch walk and placement for {k}")
        x,y,r = piece["at"][index]
        w,h = piece["size"][::-1 if r % 2 else 1]
        a,b = point["stop"]
        if (a,b) not in free or max(x-a,0,a-x-w+1)+max(y-b,0,b-y-h+1) != 1:
            raise ValueError(f"Choose a free cardinal stop beside {k}")
        side = "west" if a < x else "east" if a >= x+w else "south" if b < y else "north"
        steps.append(dict(action=k, anchor=[x,y,r], stop=[a,b], side=side))
    # Individually reachable walks can be in disconnected parts of the room.
    todo = [tuple(steps[0]["stop"])]
    free.remove(todo[0])
    while todo:
        x,y = todo.pop()
        for tile in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if tile in free:
                free.remove(tile)
                todo.append(tile)
    if any(tuple(step["stop"]) in free for step in steps):
        raise ValueError("Join the journey stops on walkable ground")
    result = dict(steps=steps, repeat=rule["repeat"])
    if "exchange" in rule:
        result["exchange"] = _exchange(rule["exchange"])
    return dict(journey=result)


# Never reserve or consume an input during intermediate steps. A failed collection
# leaves the same last step available. Avoid delete/add, even for a full pack.
_CONVERT = """      const {take, give} = plan.exchange;
      const {Item, ItemDefinition} = registry.core;
      const valid = ({id, name}) => {
        const def = ItemDefinition.forId(id);
        return def && def.getId() === id && def.getName() === name &&
               !def.isStackable() && !def.isNoted();
      };
      if (!valid(take) || !valid(give))
        return say("This workshop has incompatible item definitions.");
      const inventory = player.getInventory();
      const slot = inventory.getItems().findIndex(item =>
        item && item.getId() === take.id && item.getAmount() === 1 && item.getMeta() === null);
      if (slot < 0) return say("Bring one plain " + take.name + ".");
      if (index === steps.length - 1) {
        inventory.setItem(slot, new Item(give.id, 1));
        // Retire this offer before the host sends the updated inventory.
        progress.set(player, steps.length);
        inventory.refreshItems();
        return say("[" + steps.length + "/" + steps.length + "] " + message, true);
      }
"""


def interaction(binding):
    plugin = "Room"+str(binding["vacant_region"])
    rule = binding["journey"]
    ids = {k:binding["loc_start"]+i for i,k in enumerate(binding["pieces"])}
    x,y = binding["origin"]
    steps = []
    for step in rule["steps"]:
        a,b,r = step["anchor"]
        u,v = step["stop"]
        key = step["action"]
        steps.append(dict(id=ids[key], name=key, side=step["side"], face=r,
                          anchor=[x+a,y+b], stop=[x+u,y+v]))
    data = dict(steps=steps, repeat=rule["repeat"],
                messages={ids[k]:v["message"] for k,v in binding["actions"].items()})
    if "exchange" in rule:
        data["exchange"] = _exchange(rule["exchange"])
    body = "const plan = " + json.dumps(data, ensure_ascii=True) + ";\n"
    body += "module.exports = {name: " + json.dumps(plugin) + """, register(registry) {
  const progress = new WeakMap();
  const {steps, repeat, messages} = plan;
  const at = (loc, [x,y]) => loc.getZ() === 0 && loc.getX() === x && loc.getY() === y;
  for (const [key, message] of Object.entries(messages)) {
    const id = Number(key);
    const index = steps.findIndex(step => step.id === id);
    registry.onObjectClick(id, 1, ({player, object}) => {
      const say = (text, accepted = false) => { player.sendMessage(text); return accepted; };
      if (index < 0) return say(message, true);
      const step = steps[index];
      if (object.getId() !== id || object.getType() !== 10 || object.getFace() !== step.face ||
          !at(object.getLocation(), step.anchor) || player.getPrivateArea() != null ||
          object.getPrivateArea() != null) return say("Wrong location for this route.");
      const here = player.getLocation();
      if (!at(here, step.stop)) {
        const dx = step.stop[0] - here.getX(), dy = step.stop[1] - here.getY();
        const move = [dx && Math.abs(dx) + (dx > 0 ? " east" : " west"),
                      dy && Math.abs(dy) + (dy > 0 ? " north" : " south")].filter(Boolean);
        return say(here.getZ() ? "Return to ground level." :
          "Stand on the " + step.side + " side. Move " + move.join(" and ") + ".");
      }
      const done = progress.get(player) || 0;
      if (done === steps.length && !(repeat && index === 0))
        return say(repeat ? "Already finished. Start again at " + steps[0].name + "." : "Already finished.");
      if (done < steps.length && index !== done)
        return say((index < done ? "Already checked. " : "Out of order. ") +
          "Next: " + steps[done].name + " (" + steps[done].side + " side).");
"""
    if "exchange" in rule:
        body += _CONVERT
    body += """      progress.set(player, index + 1);
      return say("[" + (index+1) + "/" + steps.length + "] " + message, true);
    });
  }
}};
"""
    return plugin+".plugin.js", body.encode("utf8")
