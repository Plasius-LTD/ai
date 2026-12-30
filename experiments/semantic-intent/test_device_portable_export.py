"""CI discovery of forward-free portable graph requirements."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'device'))
from test_export_portable import PortableExportTests
