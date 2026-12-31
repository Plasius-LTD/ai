"""Expose synthetic projection contracts to standard CI discovery."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'device'))
from test_export_materialized import MaterializedTests
from test_projection_probe import ProbeTests
