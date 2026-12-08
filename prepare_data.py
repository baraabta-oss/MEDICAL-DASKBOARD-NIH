
from pathlib import Path
from urllib.parse import quote
import pandas as pd

# Project paths
ROOT = Path(__file__).resolve().parent
IMAGE_DIR = ROOT / "nih"
CSV_PATH = ROOT / "sample_labels.csv"
OUTPUT_DIR = ROOT / "powerbi_data"

OUTPUT_DIR.mkdir(exist_ok=True)

if not IMAGE_DIR.is_dir():
    raise FileNotFoundError(f"Folder not found: {IMAGE_DIR}")

# Load original metadata
df = pd.read_csv(CSV_PATH)

print("Original records:", len(df))
print("Unique patients:", df["Patient ID"].nunique())

# Locate PNG images, including subfolders
image_lookup = {}

for path in IMAGE_DIR.rglob("*"):
    if path.is_file() and path.suffix.lower() == ".png":
        if path.name in image_lookup:
            raise ValueError(f"Duplicate image: {path.name}")
        image_lookup[path.name] = path.relative_to(IMAGE_DIR).as_posix()

print("PNG files found:", len(image_lookup))

# Match images with metadata
df["Relative Path"] = df["Image Index"].map(image_lookup)

df["Image Available"] = df["Relative Path"].notna()

# Save missing image report
missing = df.loc[~df["Image Available"]].copy()

missing.to_csv(
    OUTPUT_DIR / "missing_images.csv",
    index=False
)

# Keep records with available images
df = df.loc[df["Image Available"]].copy()

if df.empty:
    raise RuntimeError("No CSV records matched the PNG files.")

# Sort scans by recorded follow-up number
df = df.sort_values(
    ["Patient ID", "Follow-up #", "Image Index"]
).reset_index(drop=True)

# Assign sequential scan numbers
df["Scan Number"] = (
    df.groupby("Patient ID").cumcount() + 1
)

df["Scan Label"] = df["Scan Number"].map(
    lambda n: f"Scan {n:02d}"
)

# Generate local image URLs
df["Image URL"] = df["Relative Path"].map(
    lambda path:
    "http://127.0.0.1:5000/images/" + quote(path)
)

# Preserve original age and extract valid ages in years
age_years = pd.to_numeric(
    df["Patient Age"].astype(str)
    .str.extract(r"^(\d+)Y$")[0],
    errors="coerce"
)

df["Age Years"] = age_years.where(
    age_years.between(0, 120)
)

# Improve gender labels
df["Gender"] = df["Patient Gender"].map({
    "M": "Male",
    "F": "Female"
}).fillna("Unknown")

# IMAGE TABLE
df.to_csv(
    OUTPUT_DIR / "image_master.csv",
    index=False
)

# PATIENT TABLE
patients = df.groupby("Patient ID").agg(
    Gender=("Gender", "first"),
    Total_Scans=("Image Index", "count")
).reset_index()

patients["Has 3 Scans"] = patients["Total_Scans"] >= 3

patients.to_csv(
    OUTPUT_DIR / "patient_master.csv",
    index=False
)

# FINDINGS TABLE
findings = df[
    ["Image Index", "Patient ID", "Finding Labels"]
].copy()

findings["Finding"] = findings["Finding Labels"].str.split("|")

findings = findings.explode("Finding")

findings = findings.drop(columns=["Finding Labels"])

findings.to_csv(
    OUTPUT_DIR / "findings_master.csv",
    index=False
)

# Final report
print("\n--- PREPARATION COMPLETE ---")
print("Matched images:", len(df))
print("Missing images:", len(missing))
print("Unique patients:", len(patients))
print(
    "Patients with 3+ scans:",
    patients["Has 3 Scans"].sum()
)
print("Finding records:", len(findings))
print("Output folder:", OUTPUT_DIR)
