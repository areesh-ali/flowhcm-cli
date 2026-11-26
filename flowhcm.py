#!/usr/bin/env python3
"""FlowHCM Unified CLI Executable."""

import sys
from pathlib import Path

# Add project root to sys.path if not present
root_dir = str(Path(__file__).parent.resolve())
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from flowhcm.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
