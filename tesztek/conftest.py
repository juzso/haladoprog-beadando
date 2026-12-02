"""A projekt gyökerét felvesszük az importútvonalra, hogy a tesztek bárhonnan fussanak."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
