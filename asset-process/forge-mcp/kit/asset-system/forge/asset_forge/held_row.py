"""One native call for independent views with the same camera and animation."""
import numpy as np
from PIL import Image
from .native_renderer import _run_cmd


def actor_row(lab, cache, bmp, entries, gender, seq, frame, yaw, pitch):
    _run_cmd([str(lab), str(cache), str(bmp), "zoom=984", f"yaw={yaw}", f"pitch={pitch}",
              f"gender={gender}", "cell=250x264", "aim=142", "draw=actor",
              f"seq={seq}", f"frames={frame}", *entries],
             env_extra={"W1B_BG": "4c5257", "CRAFT_FOCAL": "520", "W1B_LIGHT": "64,850,-30,-50,-30"})
    result = []
    with Image.open(bmp) as raw:
        if raw.size != (250*len(entries), 264):
            raise ValueError("Unexpected native row dimensions")
        for i in range(len(entries)):
            image = raw.crop((250*i,0,250*i+250,264)).convert("RGB")
            y,x = np.where(np.any(np.asarray(image) != (76,82,87),axis=2))
            if not len(x):
                raise ValueError("Empty native cell")
            result.append((image, bool(x.min()==0 or y.min()==0 or x.max()==249 or y.max()==263)))
    return result
