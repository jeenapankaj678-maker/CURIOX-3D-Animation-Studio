"""Shared core pipeline modules for CURIOX All-in-One."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SKILL_SCRIPTS_DIR = REPO_ROOT / ".agents" / "skills" / "curiox-3d-animation" / "scripts"
MODES_DIR = REPO_ROOT / "curiox" / "modes"
ASSETS_REGISTRY_PATH = REPO_ROOT / "curiox" / "assets_registry.json"
