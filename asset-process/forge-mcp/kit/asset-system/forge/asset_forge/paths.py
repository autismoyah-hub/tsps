"""Cross-platform, zero-context machine path resolution for OSRS Asset Forge v3.0.

Works on ANY computer (Windows, macOS, Linux) with zero prior context:
- Core codec, OSRS software renderer, mesh auditor, concept fidelity scorer, image ops,
  prompts, TSPS packager, canvas gallery, and MCP server have ZERO external directory requirements.
- Set `OSRS_FORGE_STRICT_ISOLATION=1` to disable all workstation / Program Files / undeclared
  fallback probes so only explicitly supplied PATH or `OSRS_*` env overrides resolve.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

FORGE_ROOT = Path(__file__).resolve().parent.parent
DOMAINS_DIR = FORGE_ROOT / "domains"
DOMAINS_LOCK = DOMAINS_DIR / "LOCK.sha256"
PLAYBOOKS_DIR = FORGE_ROOT / "playbooks"
BLENDER_TEMPLATES_DIR = FORGE_ROOT / "blender_templates"
SHARED_MODELING_ROOT = FORGE_ROOT.parent.parent


def is_strict_isolation() -> bool:
    return os.environ.get("OSRS_FORGE_STRICT_ISOLATION", "1").strip().lower() in ("1", "true", "yes")


def _detect_teacher_fable() -> Path | None:
    if is_strict_isolation():
        return None
    env = os.environ.get("OSRS_TEACHER_FABLE")
    if env is not None:
        p = Path(env)
        return p if p.is_dir() else None
    for candidate in (
        SHARED_MODELING_ROOT.parent / "teacher-fable",
    ):
        if candidate.is_dir():
            return candidate
    return None


def _detect_blender() -> Path | None:
    env = os.environ.get("OSRS_BLENDER_EXE")
    if env is not None:
        p = Path(env)
        return p if p.is_file() else None
    found = shutil.which("blender")
    if found:
        return Path(found)
    if is_strict_isolation():
        return None
    # Windows Program Files scan (newest version first)
    win_base = Path(r"C:\Program Files\Blender Foundation")
    if win_base.is_dir():
        for exe in sorted(win_base.glob("Blender*/blender.exe"), reverse=True):
            if exe.is_file():
                return exe
    # macOS / Linux common paths
    for cand in (
        Path("/Applications/Blender.app/Contents/MacOS/Blender"),
        Path("/usr/bin/blender"),
        Path("/snap/bin/blender"),
    ):
        if cand.is_file():
            return cand
    return None


def _detect_ffmpeg() -> Path | None:
    env = os.environ.get("OSRS_FFMPEG_EXE")
    if env is not None:
        p = Path(env)
        return p if p.is_file() else None
    found = shutil.which("ffmpeg")
    if found:
        return Path(found)
    if is_strict_isolation():
        return None
    try:
        import imageio_ffmpeg  # type: ignore

        p = Path(imageio_ffmpeg.get_ffmpeg_exe())
        if p.is_file():
            return p
    except Exception:
        pass
    tf = _detect_teacher_fable()
    if tf:
        for pat in (
            ".venv-3d/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
            ".venv-3d/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
        ):
            for cand in sorted(tf.glob(pat), reverse=True):
                if cand.is_file():
                    return cand
    return None


def _detect_node() -> Path | None:
    env = os.environ.get("OSRS_NODE_EXE")
    if env is not None:
        p = Path(env)
        return p if p.is_file() else None
    found = shutil.which("node")
    if found:
        return Path(found)
    if is_strict_isolation():
        return None
    for cand in (
        Path(r"C:\Program Files\nodejs\node.exe"),
        Path("/usr/local/bin/node"),
        Path("/usr/bin/node"),
    ):
        if cand.is_file():
            return cand
    return None


def get_node_exe() -> Path | None:
    return _detect_node()


def get_blender_env(extra_env: dict[str, str] | None = None) -> dict[str, str]:
    """Return an env dict for headless Blender with `blender_templates` and `FORGE_ROOT` prepended to `PYTHONPATH`."""
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    bt_dir = str(BLENDER_TEMPLATES_DIR.resolve())
    fg_dir = str(FORGE_ROOT.resolve())
    prev_pp = env.get("PYTHONPATH", "")
    parts = [p for p in (bt_dir, fg_dir, prev_pp) if p]
    env["PYTHONPATH"] = os.pathsep.join(parts)
    return env


def get_arena_view_exe() -> Path | None:
    for env_key in ("OSRS_ARENA_VIEW", "OSRS_ARENA_VIEW_EXE"):
        env = os.environ.get(env_key)
        if env:
            p = Path(env)
            return p if p.is_file() else None
    if is_strict_isolation():
        return None
    found = shutil.which("arena_view")
    if found:
        return Path(found)
    tf = _detect_teacher_fable()
    if tf:
        cand = tf / "client-build" / "rust-client" / "target" / "release" / "examples" / "arena_view.exe"
        if cand.is_file():
            return cand
    return None


def get_arena_clock_exe() -> Path | None:
    env = os.environ.get("OSRS_ARENA_CLOCK_EXE")
    if env:
        p = Path(env)
        return p if p.is_file() else None
    if is_strict_isolation():
        return None
    tf = _detect_teacher_fable()
    if tf:
        cand = (
            tf
            / "builds"
            / "osrs-tweak-lab"
            / "boss-eclipse-yama"
            / "scratch"
            / "clocked-arena"
            / "target"
            / "release"
            / "arena-clock.exe"
        )
        if cand.is_file():
            return cand
    return None


def get_w1b_lab_exe(*, require_eclipse_track: bool = True) -> Path | None:
    """Resolve native w1b_lab.exe. Pinned ECLIPSE_TRACK=True copy (13,661,284 B) supports BVH posed-mesh dumps."""
    env = os.environ.get("OSRS_W1B_LAB_EXE")
    if env:
        p = Path(env)
        return p if p.is_file() else None
    if is_strict_isolation():
        return None
    for local_cand in (
        FORGE_ROOT / "bin" / "w1b_lab.exe",
        Path.home() / ".t3" / "scratch" / "forge-v6-msi-blind" / "bin" / "w1b_lab.exe",
    ):
        if local_cand.is_file():
            return local_cand
    tf = _detect_teacher_fable()
    if tf:
        tracked = tf / "builds" / "w3-proof-obsidian-arsenal-v2" / "w1b_lab.exe"
        if tracked.is_file():
            return tracked
        if not require_eclipse_track:
            render_only = tf / "builds" / "research-w1b-armour-sets" / "w1b_lab.exe"
            if render_only.is_file():
                return render_only
    return None


def get_research_items_exe() -> Path | None:
    env = os.environ.get("OSRS_RESEARCH_ITEMS_EXE")
    if env:
        p = Path(env)
        return p if p.is_file() else None
    if is_strict_isolation():
        return None
    tf = _detect_teacher_fable()
    if tf:
        cand = tf / "client-build" / "rust-client" / "target" / "release" / "examples" / "research_items.exe"
        if cand.is_file():
            return cand
    return None


def get_hf_venv_python() -> Path | None:
    env = os.environ.get("OSRS_HF_VENV_PYTHON")
    if env:
        p = Path(env)
        return p if p.is_file() else None
    if is_strict_isolation():
        return None
    tf = _detect_teacher_fable()
    if tf:
        for cand in (
            tf / ".venv-3d" / "Scripts" / "python.exe",
            tf / ".venv-3d" / "bin" / "python",
        ):
            if cand.is_file():
                return cand
    return None


def get_crispness_baseline_json() -> Path | None:
    """Private workstation real-boss crispness baseline JSON (never committed to git, Rule 6)."""
    env = os.environ.get("OSRS_CRISPNESS_BASELINE_JSON")
    if env:
        p = Path(env)
        return p if p.is_file() else None
    if is_strict_isolation():
        return None
    tf = _detect_teacher_fable()
    if tf:
        cand = tf / "builds" / "research-q1-jagex-quality-judge" / "data" / "panel-metrics.json"
        if cand.is_file():
            return cand
    return None


def get_rev239_cache_dir() -> Path | None:
    for env_key in ("OSRS_CACHE_239", "OSRS_REV239_CACHE"):
        env = os.environ.get(env_key)
        if env:
            p = Path(env)
            return p if p.is_dir() else None
    if is_strict_isolation():
        return None
    return None


def get_animlib_dir() -> Path | None:
    if is_strict_isolation():
        return None
    tf = _detect_teacher_fable()
    if tf:
        cand = tf / "builds" / "research-animation"
        if cand.is_dir():
            return cand
    return None


def get_fxpack_py() -> Path | None:
    configured = os.environ.get("OSRS_FXPACK_PY")
    if configured:
        script = Path(configured)
        return script if script.is_file() else None
    if is_strict_isolation():
        return None
    tf = _detect_teacher_fable()
    if tf:
        cand = tf / "builds" / "research-effects2" / "fxpack.py"
        if cand.is_file():
            return cand
    return None


def get_tsps_repo_root() -> Path | None:
    if is_strict_isolation():
        return None
    env = os.environ.get("OSRS_TSPS_REPO")
    if env:
        p = Path(env)
        return p if p.is_dir() else None
    for cand in (
        SHARED_MODELING_ROOT.parent / "tsps-work" / "tsps",
    ):
        if cand.is_dir():
            return cand
    return None


def get_teacher_fable_root() -> Path | None:
    """Dynamic lookup so env overrides (e.g. zero-context tests) take effect immediately."""
    return _detect_teacher_fable()


def get_blender_exe() -> Path | None:
    return _detect_blender()


def get_ffmpeg_exe() -> Path | None:
    return _detect_ffmpeg()


def get_default_gallery_root() -> Path:
    env = os.environ.get("OSRS_FORGE_RUNS")
    if env:
        return Path(env)
    tf = get_teacher_fable_root()
    if tf and tf.is_dir():
        return tf / "forge-runs"
    try:
        return Path.home() / ".osrs-asset-forge" / "runs"
    except RuntimeError:
        import tempfile

        return Path(tempfile.gettempdir()) / ".osrs-asset-forge" / "runs"


def best_python() -> str:
    """Prefer env override or adapter venv with numpy/PIL when present, else current Python."""
    env = os.environ.get("OSRS_ADAPTER_PYTHON")
    if env and Path(env).is_file():
        return env
    if is_strict_isolation():
        return sys.executable
    for cand in (
        FORGE_ROOT / ".venv" / "Scripts" / "python.exe",
        FORGE_ROOT / ".venv" / "bin" / "python",
    ):
        if cand.is_file():
            return str(cand)
    return sys.executable


# Backwards-compatible module constants (evaluated at import; helpers above are always fresh)
TEACHER_FABLE_ROOT = get_teacher_fable_root() or FORGE_ROOT.parent
ADAPTER_VENV_PY = Path(best_python())
BLENDER_EXE = get_blender_exe() or Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
DEFAULT_GALLERY_ROOT = get_default_gallery_root()

PATHCTL_PY = TEACHER_FABLE_ROOT / "paths" / "pathctl.py"
TSPS_BUDGET_PY = TEACHER_FABLE_ROOT / "tools" / "tsps_budget.py"
STRETCHCHECK_PY = TEACHER_FABLE_ROOT / "tools" / "stretchcheck.py"
MOTIONDELTA_PY = TEACHER_FABLE_ROOT / "tools" / "motiondelta.py"
OSRSCACHE_PY = TEACHER_FABLE_ROOT / "tools" / "osrscache.py"
CLEANCHECK_PY = TEACHER_FABLE_ROOT / "builds" / "research-clean" / "cleancheck.py"
DIVERSITY_GATE_PY = (
    TEACHER_FABLE_ROOT / "builds" / "creativity-dial-a038" / "visual-innovation" / "visual_diversity_gate.py"
)
THEME_REGISTRY_PY = (
    TEACHER_FABLE_ROOT / "builds" / "creativity-dial-a038" / "visual-innovation" / "theme_registry.py"
)
NPC_PY = TEACHER_FABLE_ROOT / "builds" / "research-npc" / "npc.py"
