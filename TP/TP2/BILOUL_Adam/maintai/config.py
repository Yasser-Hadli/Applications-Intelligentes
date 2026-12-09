from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sensors.csv"
MODELS = ROOT / "models"
FEATURES = ("temperature_c", "vibration_mm_s", "load_pct", "runtime_hours")
TARGET = "failure"
THRESHOLD = 0.5
