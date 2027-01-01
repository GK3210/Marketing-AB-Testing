"""Central configuration: paths, colours, plotting style."""
from pathlib import Path
import matplotlib as mpl

ROOT = Path(__file__).resolve().parents[1]
RAW_CANDIDATES = [ROOT / "data" / "marketing_AB.csv", ROOT / "marketing_AB.csv", ROOT / "data" / "raw" / "marketing_AB.csv"]
RAW_FILE = next((p for p in RAW_CANDIDATES if p.exists()), RAW_CANDIDATES[0])
PROCESSED_DIR = ROOT / "data" / "processed"
CLEAN_FILE = PROCESSED_DIR / "marketing_ab_features.csv"
RESULTS_DIR = ROOT / "outputs"
TABLES_DIR = RESULTS_DIR / "segment_tables"
IMG_ROOT = ROOT / "images"
IMG_EDA = ROOT / "images" / "eda"
IMG_AB = ROOT / "images" / "ab_test"
IMG_DASH = ROOT / "images" / "dashboard"
REPORTS_DIR = ROOT / "reports"
EXCEL_DIR = ROOT / "excel"
NOTEBOOK_DIR = ROOT / "notebooks"

for _p in (PROCESSED_DIR, TABLES_DIR, IMG_EDA, IMG_AB, IMG_DASH, REPORTS_DIR, EXCEL_DIR, NOTEBOOK_DIR):
    _p.mkdir(parents=True, exist_ok=True)

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAYPART_ORDER = ["Night (0-5)", "Morning (6-11)", "Afternoon (12-17)", "Evening (18-23)"]
BUCKET_LABELS = ["1", "2-5", "6-10", "11-20", "21-50", "51-100", ">100"]
BUCKET_EDGES = [0, 1, 5, 10, 20, 50, 100, float("inf")]

GROUP_LABEL = {"ad": "Ad (Treatment)", "psa": "PSA (Control)"}
C_AD = "#2878D0"
C_PSA = "#2CA579"
C_GOOD = "#0B2E6B"
C_BAD = "#DC2626"
C_GREY = "#6B7280"
C_DARK = "#111827"
C_BG = "#F3F4F6"

ALPHA = 0.05
SEED = 42


def apply_style():
    mpl.use("Agg")
    mpl.rcParams.update({
        "figure.dpi": 100, "savefig.dpi": 150, "savefig.bbox": "tight",
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.25, "grid.linestyle": "--",
        "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left",
        "axes.edgecolor": "#9CA3AF", "legend.frameon": False,
    })
