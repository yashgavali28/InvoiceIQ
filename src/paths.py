"""All generated files stay relative to this project."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
CLEAN = DATA / "processed"
KEYS = DATA / "answer_keys"
TEMPLATES = DATA / "templates"
SAMPLES = ROOT / "samples"
REPORTS = ROOT / "reports"
CHARTS = ROOT / "visualizations"
MODEL = ROOT / "models" / "matcher.joblib"
DB = ROOT / "database" / "invoiceiq.sqlite"
SPLITS = ("train", "validation", "test")


def make_dirs():
    for folder in (RAW, CLEAN, KEYS, TEMPLATES, SAMPLES, REPORTS, CHARTS,
                   MODEL.parent, DB.parent, *(DATA / name for name in SPLITS)):
        folder.mkdir(parents=True, exist_ok=True)
