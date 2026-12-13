# Held art experimental kit

Unpack in a fresh folder beside the working installation. Leave the previous version intact. Use a local Python environment with NumPy, Pillow and SciPy. Check [setup](asset-system/forge/START.md) and [held playbook](asset-system/forge/playbooks/weapon_hd.md). Run the offline checks from this folder.

~~~text
python -I -B asset-system/forge/tests/test_sculpt.py -v
~~~

For a native order, configure strict isolation and local rev239 tools as in the playbook. The full motion scan needs a W1B lab with pose output enabled. Cache data, native executables and concept services are separate dependencies. No artwork or reference data comes with this kit. A missing cache leaves the numerical fixtures usable.

Start the local stdio server with python -I -B asset-system/forge/mcp/server.py. Ask get_agent_bootstrap for domain_id weapon_hd and compact true. Keep working data in a separate private folder. Give tools absolute paths. Use find_held_references with probe_tracking true, a sentence and an unused output directory. Check tracking.status before modelling. If poses are missing leave the original viewer in OSRS_W1B_LAB_EXE and add the absolute path of a trusted tracking build to OSRS_W1B_TRACK_LABS. Restart Forge and try again. Check the recording for both fits before tracing authored forms. Preserve the lab digest. Attach the real peer views to the approved concept generator and save its output and request. A sketch alone cannot establish concept service use. Inspect the game views, create an original grounded concept, then use sculpt_held_art. Preserve the original JSON, output and reports. To recover an interrupted order, reopen its last source and use a new output stem. For rollback, restore the previous server entry and remove only the extracted kit after the server exits.

This distribution defaults to strict isolation. Configure OSRS_CACHE_239, OSRS_W1B_LAB_EXE and OSRS_RESEARCH_ITEMS_EXE. Use OSRS_FXPACK_PY for the bundled asset-system/builds/research-effects2/fxpack.py. External history scans require explicit extra_roots or OSRS_FORGE_HISTORY_ROOTS with paths separated by the OS path separator. A missing history declaration leaves corpus coverage incomplete. Never infer originality from an incomplete scan.

## Reshape a relationship

Name what must stay separate, what must touch and what should stay quiet. Start from a fresh original source with named rails, sweeps or folded rims. First render it unchanged. Try one competing roll. Check whether the empty space between regions survives the opposite profile. If several parts vanish together, bend their parent in depth before adding thickness. Keep a solid motif unchanged as a control.

For sculpt_held_art supply source, a new sibling destination and an edit object like this. Replace the names and coordinates with your own. Use preserve true and inspect the remaining losses.

~~~json
{"shape":[
  {"names":["arch"],"axis":[1,0,0],"knots":[[-20,0,0,0],[0,0,12,0],[24,0,0,0]]},
  {"name":"thread","links":[["arch",0.5],null,["arch",3]]}
]}
~~~

Each knot gives distance along the normalized axis from the origin followed by xyz displacement. Offsets interpolate linearly and stay constant beyond the last knot. Include zero anchors to protect the base. Each link sets one path centre to a fractional zero-based station on an earlier shaped path. Null leaves it alone. Link last, rerun the whole recipe after changing a parent. A link is sampled once. Widths and twists are retained. Check tips, folded peaks, inferred seams and actual attachment by eye after snapping. To undo, replay the untouched input without the edit.

For aligned front and side drawings use an operation such as {"names":["arch"],"guides":[[40,0,0,0,0],[60,4,1,7,9]]}. Rows are height, current x and y, then desired x and y in author units. Mark corresponding centres manually. Never infer model units from perspective screenshots. This corrects a displaced path. A flattened section with unchanged centre needs new widths or a redrawn rim. A folded panel that turns inside out needs a new drawing. Save the original alongside failures. Compare the same native cameras, alternate backgrounds, motion, contacts and true icon. A visible accent alone cannot establish identity.

For separate regions that should leave air between them, add inspect_pairs to trace_held_motion, for example [["left","right"]]. Inspect the tightest reported frame in the native client. An overlapping projected extent may still have a clear opening. Touching parts are poor candidates. The eight bearings are relative to the pose coordinate system. They do not map directly to the live camera. Compare only matched jobs. If separation improves at the expense of the front contour, undo and rework the joint.
