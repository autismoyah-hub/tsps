"use strict";
// Written by osrskit export, the same file for every asset. Registers what data/unified/*.json hold: definitions of creatures and objects
// (here and not in custom-definitions.json, whose rows are checked before the server has loaded custom animations, so that one naming ours is skipped),
// and the sampled clips of weighted skins; and which clips a creature hits, blocks and dies with: a creature the server knows nothing about gets a
// person's punch and a person's death, which fold any other skeleton.
const fs = require("node:fs");
const path = require("node:path");
const DATA = path.join(__dirname, "data", "unified");
const combat = {};

function registerAssets(api) {
  const { CacheDefinitions } = api.core;
  for (const file of fs.existsSync(DATA) ? fs.readdirSync(DATA).sort() : []) {
    if (!file.endsWith(".json")) continue;
    const { definitions = [], sampled = [], ...rest } = JSON.parse(fs.readFileSync(path.join(DATA, file), "utf8"));
    for (const rows of sampled) CacheDefinitions.registerSampledAnimations(rows, `unified:${file}:${rows[0].id}`);
    CacheDefinitions.registerCustomDefinitions(definitions, `unified:${file}`);
    Object.assign(combat, rest.combat);
    api.log(`unified asset ${file}: ${definitions.length} definition(s), ${sampled.length} sampled clip(s)`);
  }
}

function setCombatClips({ NpcDefinition }) {
  for (const [id, clips] of Object.entries(combat)) Object.assign(NpcDefinition.forId(Number(id)), clips);
}

module.exports = {
  name: "UnifiedAssets",
  description: "Creatures, objects and weighted clips exported by osrskit, from data/unified.",
  register(api) {
    registerAssets(api);
    api.onServerStartup(setCombatClips.bind(null, api.core));
  },
};
