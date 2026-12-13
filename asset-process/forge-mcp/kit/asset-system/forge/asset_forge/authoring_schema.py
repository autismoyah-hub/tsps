"""Keep tool discovery independent of optional numerical and imaging libraries."""

REVISIONS = ("r561", "r601", "r614")

# Registration is deliberately separate from the paused donor converter.
def _record(**properties):
    return dict(type="object", properties=properties, required=list(properties),
                additionalProperties=False)


def _indices(size=None):
    return dict(type="array", items=dict(type="integer", minimum=0),
                **(dict(minItems=size, maxItems=size) if size else dict(minItems=1)))


_PATH = dict(type="string", minLength=1)
_PATCH = dict(part=_PATH, pitch=dict(type="integer", minimum=1, maximum=2048),
              width=dict(type="integer", minimum=1, maximum=2048))
_CHANNEL = _record(**_PATCH, rails=dict(type="array", minItems=3, items=_indices(5)),
                   roles=dict(type="array", minItems=2, maxItems=2, uniqueItems=True, items=_PATH),
                   band=dict(type="integer", minimum=1, maximum=100))
_PLANE = _record(**_PATCH, axes=_indices(3), faces=_indices())
_JOB = _record(room_spec=_PATH, piece=_PATH, material=dict(type="integer", minimum=0, maximum=65535),
               texture=dict(type="integer", minimum=0, maximum=32766),
               patches=dict(type="array", minItems=1, maxItems=255,
                            items=dict(oneOf=[_CHANNEL, _PLANE])))
FLOW_TOOL = {
    "name": "highrev_flow_study",
    "description": "Survey local later materials and rev239 clocks with source_cache, source_rev and native_cache. Add job and fresh out_dir to build matched private studies of original indexed room surfaces. See highrev_port for rails and axes. No donor or shader conversion.",
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "properties": dict(source_cache=_PATH, source_rev=dict(type="string", enum=list(REVISIONS)),
                           native_cache=_PATH, job=_JOB, out_dir=_PATH),
        "required": ["source_cache", "source_rev", "native_cache"],
    },
}

BEAT_PROPERTIES = {
    "panel_side": {"type": "string", "enum": ["auto", "left", "right"],
                   "description": "Gameplay opening. Auto protects marked boxes, preferring left on ties."},
    "beats": {
        "type": "array", "minItems": 1, "maxItems": 16,
        "description": "Visible windows [start_s,end_s) from first picture. Box [left,top,right,bottom] on padded 1280x840 gameplay. Include the opening.",
        "items": {
            "type": "object", "additionalProperties": False,
            "required": ["name", "start_s", "end_s", "box"],
            "properties": {
                "name": {"type": "string", "minLength": 1, "maxLength": 48},
                "start_s": {"type": "number", "minimum": 0},
                "end_s": {"type": "number", "exclusiveMinimum": 0},
                "box": {"type": "array", "minItems": 4, "maxItems": 4,
                        "items": {"type": "integer", "minimum": 0, "maximum": 1280}},
            },
        },
    },
}
