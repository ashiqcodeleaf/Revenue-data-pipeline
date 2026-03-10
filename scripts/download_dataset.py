"""
download_dataset.py
-------------------
Downloads the real e-commerce dataset from Kaggle:
  https://www.kaggle.com/datasets/carrie1/ecommerce-data

Methods (tried in order):
  1. kagglehub  — official Kaggle SDK (pip install kagglehub)
  2. kaggle CLI — requires ~/.kaggle/kaggle.json credentials
  3. Manual     — prints instructions if all else fails

Setup (one-time):
  1. Create a Kaggle account at https://www.kaggle.com
  2. Go to Settings → API → Create New Token
  3. Save the downloaded kaggle.json to:
       Windows: C:\\Users\\<YOU>\\.kaggle\\kaggle.json
       Linux:   ~/.kaggle/kaggle.json

Usage:
    python scripts/download_dataset.py
"""

import os
import sys
import shutil
import glob

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
OUTPUT_FILE = os.path.join(RAW_DIR, "ecommerce_data.csv")

KAGGLE_DATASET = "carrie1/ecommerce-data"


def download_with_kagglehub():
    """Download using kagglehub (recommended)."""
    try:
        import kagglehub
    except ImportError:
        print("  kagglehub not installed. Trying next method...")
        return False

    try:
        print("  Downloading via kagglehub...")
        path = kagglehub.dataset_download(KAGGLE_DATASET)
        print(f"  ✓ Downloaded to: {path}")

        # Find the CSV file in the downloaded path
        csv_files = glob.glob(os.path.join(path, "**", "*.csv"), recursive=True)
        if not csv_files:
            print(f"  ✗ No CSV files found in {path}")
            return False

        # Copy the first CSV to our raw data directory
        src = csv_files[0]
        os.makedirs(RAW_DIR, exist_ok=True)
        shutil.copy2(src, OUTPUT_FILE)
        print(f"  ✓ Copied → {os.path.abspath(OUTPUT_FILE)}")
        return True

    except Exception as e:
        print(f"  ✗ kagglehub failed: {e}")
        return False


def download_with_kaggle_cli():
    """Download using kaggle CLI."""
    try:
        import subprocess
        result = subprocess.run(
            ["kaggle", "datasets", "download", "-d", KAGGLE_DATASET, "-p", RAW_DIR, "--unzip"],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            # Find the downloaded CSV
            csv_files = glob.glob(os.path.join(RAW_DIR, "*.csv"))
            if csv_files:
                # Rename to our standard filename if needed
                src = csv_files[0]
                if os.path.abspath(src) != os.path.abspath(OUTPUT_FILE):
                    shutil.move(src, OUTPUT_FILE)
                print(f"  ✓ Downloaded via kaggle CLI → {os.path.abspath(OUTPUT_FILE)}")
                return True
            else:
                print(f"  ✗ Download succeeded but no CSV found in {RAW_DIR}")
                return False
        else:
            print(f"  ✗ kaggle CLI error: {result.stderr.strip()}")
            return False
    except FileNotFoundError:
        print("  kaggle CLI not found. Trying next method...")
        return False
    except Exception as e:
        print(f"  ✗ kaggle CLI failed: {e}")
        return False


def print_manual_instructions():
    """Print manual download instructions as fallback."""
    print("\n" + "=" * 70)
    print("  MANUAL DOWNLOAD REQUIRED")
    print("=" * 70)
    print()
    print("  Could not download automatically. Please download manually:")
    print()
    print("  1. Go to: https://www.kaggle.com/datasets/carrie1/ecommerce-data")
    print("  2. Click 'Download' (requires free Kaggle account)")
    print("  3. Extract the ZIP file")
    print(f"  4. Place the CSV file at:")
    print(f"     {os.path.abspath(OUTPUT_FILE)}")
    print()
    print("  ── OR set up Kaggle API credentials ──")
    print()
    print("  1. Go to https://www.kaggle.com → Settings → API → Create New Token")
    print("  2. Save kaggle.json to:")
    home = os.path.expanduser("~")
    print(f"     {os.path.join(home, '.kaggle', 'kaggle.json')}")
    print("  3. Re-run: python scripts/download_dataset.py")
    print()
    print("=" * 70)


def download():
    """Try all download methods in order."""
    print("── Downloading E-Commerce Dataset from Kaggle ──")
    print(f"   Dataset: {KAGGLE_DATASET}")
    print(f"   Target : {os.path.abspath(OUTPUT_FILE)}")
    print()

    # Check if already downloaded
    if os.path.exists(OUTPUT_FILE):
        size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
        print(f"✓ Dataset already exists ({size_mb:.1f} MB). Skipping download.")
        print(f"  Path: {os.path.abspath(OUTPUT_FILE)}")
        print("  (Delete the file and re-run to force re-download)")
        return OUTPUT_FILE

    os.makedirs(RAW_DIR, exist_ok=True)

    # Method 1: kagglehub
    print("[1/2] Trying kagglehub...")
    if download_with_kagglehub():
        return verify_dataset()

    # Method 2: kaggle CLI
    print("[2/2] Trying kaggle CLI...")
    if download_with_kaggle_cli():
        return verify_dataset()

    # Fallback: manual instructions
    print_manual_instructions()
    sys.exit(1)


def verify_dataset():
    """Quick verification of the downloaded dataset."""
    if not os.path.exists(OUTPUT_FILE):
        print("✗ Dataset file not found after download.")
        sys.exit(1)

    import pandas as pd
    df = pd.read_csv(OUTPUT_FILE, encoding="unicode_escape", nrows=5)
    size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)

    print(f"\n── Dataset Verification ──")
    print(f"  File size : {size_mb:.1f} MB")
    print(f"  Columns   : {list(df.columns)}")
    print(f"  Preview   :")
    print(df.head(3).to_string(index=False))
    print(f"\n✓ Dataset ready at: {os.path.abspath(OUTPUT_FILE)}")
    return OUTPUT_FILE


if __name__ == "__main__":
    download()
