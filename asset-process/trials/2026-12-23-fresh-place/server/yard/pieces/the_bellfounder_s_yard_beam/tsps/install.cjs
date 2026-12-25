"use strict";
// node install.cjs PATH/TO/server     copies server/ over it and adds merge/ to its two lists (a row with the same kind and id is replaced). Restart after.
const fs = require("node:fs"), path = require("node:path");
const to = path.resolve(process.argv[2] ?? "");
if (!process.argv[2] || !fs.existsSync(path.join(to, "data", "definitions"))) throw new Error("usage: node install.cjs PATH/TO/server (the folder that holds data/definitions)");
const own = path.join(__dirname, "server"), merge = path.join(__dirname, "merge"), at = (name) => path.join(to, "data", "definitions", name);
const read = (file, none) => (fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : none);
const join = (old, add) => [...old.filter((a) => !add.some((b) => a.kind === b.kind && a.id === b.id)), ...add];
fs.cpSync(own, to, { recursive: true });
const items = read(path.join(merge, "custom-items.json")), defs = read(path.join(merge, "custom-definitions.json"));
if (items) fs.writeFileSync(at("custom-items.json"), JSON.stringify(join(read(at("custom-items.json"), []), items), null, 2) + "\n");
if (defs) { const old = read(at("custom-definitions.json"), { version: 1, rows: [] }); fs.writeFileSync(at("custom-definitions.json"), JSON.stringify({ ...old, assets: join(old.assets ?? [], defs.assets) }, null, 2) + "\n"); }
console.log(`installed into ${to}: ${items?.length ?? 0} item(s), ${defs?.assets.length ?? 0} model, clip and effect file(s). Restart the server.`);
