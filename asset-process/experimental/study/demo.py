"""Exercise both sides of a handoff without a game installation."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil

from osrskit import sheet

from .brief import brief, candidates
from .files import packet
from .source import inspect


def demo(destination):
    from example.designs import design
    from example.build import build

    templates = Path(__file__).resolve().parents[1] / "example"
    with packet(destination) as work:
        chooser = work / "selector"
        maker = work / "maker"
        body = work / "worked"
        chooser.mkdir()
        body.mkdir()
        files = [chooser / "01.glb", chooser / "02.glb"]
        for i, path in enumerate(files):
            design(path, long_bill=(i == 1))
        # Keep temporary staging paths out of the instructions a new maker sees.
        with redirect_stdout(StringIO()):
            candidates(files, chooser / "choices.png")
        # The teaching example always uses the second drawing. People choose in real trials.
        with redirect_stdout(StringIO()):
            brief(files[1], maker, height=230, size=2)
        if {p.name for p in maker.iterdir()} != {"sheet.png", "above.png", "BRIEF.md"}:
            raise ValueError("Unexpected maker packet contents")
        turns = [0, 90, 180, 35]
        sheet.read(maker / "sheet.png", high=230, turns=turns)
        for name in ("build.py", "landmarks.csv", "notes.md"):
            shutil.copyfile(templates / name, body / name)
        build(body)
        report = inspect(body, height=230, size=2)
        if report["issues"]:
            raise ValueError(", ".join(report["issues"]))
        (work / "checks.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf8", newline="\n")
        with redirect_stdout(StringIO()):
            sheet.beside(body / "model.bin", maker / "sheet.png", work / "fit.png",
                         high=230, turns=turns)
    print(f"Ready in {Path(destination).resolve()} with {report['triangles']} solid triangles.")
    print("Only maker/ goes to an independent maker. Keep selector/ and worked/ separate.")
