"""Expose nested CPU-only exporter requirements to the existing CI discovery."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'device'))
from test_export_best import ExportTests
