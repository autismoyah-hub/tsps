"""Portable tools for original walkable scenery."""

ROOM_TOOLS = [{'name': 'find_room_peers',
  'description': 'Choose four distinct families from a local annotated room library for function, craft, '
                 'contrast and caution. Verify two intact native views per family.',
  'inputSchema': {'type': 'object',
                  'properties': {'library': {'type': 'string'},
                                 'brief': {'type': 'string'},
                                 'job': {'type': 'string'}},
                  'required': ['library', 'brief', 'job'],
                  'additionalProperties': False}},
 {'name': 'compose_room',
  'description': 'Compile a walk-1 scene from local JSON into editable native modules and a walk map. Test '
                 'standing and between-tile clearance. Try moves, tones or explore. Use join.fit=exact for '
                 'paving and mats keyed by action to mark stops. Actions alone give feedback. Add journey '
                 '(steps, repeat) for ordered server checks. Optional journey.exchange replaces one plain '
                 'inventory item at the final stop. Inspect effects. '
                 'Use a new output folder.',
  'inputSchema': {'type': 'object',
                  'properties': {'source': {'type': 'string'},
                                 'out_dir': {'type': 'string'},
                                 'moves': {'type': 'object'},
                                 'tones': {'type': 'object'},
                                 'locked': {'type': 'array'},
                                 'explore': {'type': 'string'}},
                  'required': ['source', 'out_dir'],
                  'additionalProperties': False}},
 {'name': 'verify_room_walk',
  'description': 'Check exported bytes, walks and effects. Separate feedback_only actions from an ordered route or item exchange. Test '
                 'stationary blockers with crowd or try opposing travellers with passing set to the walk '
                 'name.',
  'inputSchema': {'type': 'object',
                  'properties': {'order': {'type': 'string'},
                                 'package': {'type': 'string'},
                                 'passing': {'type': 'string'},
                                 'crowd': {'type': 'array',
                                           'items': {'type': 'array',
                                                     'items': {'type': 'integer'},
                                                     'minItems': 2,
                                                     'maxItems': 2},
                                           'maxItems': 128}},
                  'required': ['order', 'package'],
                  'additionalProperties': False}},
 {'name': 'stage_room',
  'description': 'Check a walk-1 step and its sightlines. Set centre to a cache tile and actor to {id,size} '
                 'or {model,size}. Add capture for native views and proof=true for room export inputs.',
  'inputSchema': {'type': 'object',
                  'properties': {'order': {'type': 'string'},
                                 'centre': {'type': 'array'},
                                 'actor': {'type': 'object'},
                                 'walk': {'type': 'string'},
                                 'stop': {'type': 'integer'},
                                 'plane': {'type': 'integer'},
                                 'capture': {'type': 'string'},
                                 'proof': {'type': 'boolean'},
                                 'cache_revision': {'type': 'integer', 'enum': [239]}},
                  'required': ['order', 'centre', 'actor', 'walk'],
                  'additionalProperties': False}}]
