#!/usr/bin/env python3
"""
CLI entry point for a single lead-finding run.

Usage:
    python scripts/run_once.py
    python scripts/run_once.py --target 50 --location "תל אביב" --export csv
    python scripts/run_once.py --target 20 --max-iter 2 --min-score 40 --export both
"""

import sys
from pathlib import Path

# Allow running from project root without installing package
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from batmitzvah_leads.pipeline.runner import main

if __name__ == "__main__":
    main()
