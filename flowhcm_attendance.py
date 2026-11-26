#!/usr/bin/env python3
"""FlowHCM attendance-request submitter and CLI runner.

Maintained for 100% backward compatibility with existing workflows and commands.
Delegates directly to the unified `flowhcm` engine.
"""

import sys
from pathlib import Path

root_dir = str(Path(__file__).parent.resolve())
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from flowhcm.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
