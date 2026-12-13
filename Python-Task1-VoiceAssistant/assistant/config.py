import json
import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
log = logging.getLogger("assistant")


def load_json(name, default):
    """Load a JSON file. A broken file is logged, never fatal."""
    try:
        data = json.loads((ROOT / name).read_text(encoding="utf-8"))
        if isinstance(data, type(default)):
            return data
        log.error("%s has the wrong top-level type; ignoring it", name)
    except (OSError, ValueError) as exc:
        log.error("Could not load %s: %s", name, exc)
    return default


CONFIG = load_json("config.json", {})
KNOWLEDGE = load_json("knowledge_base.json", {})
