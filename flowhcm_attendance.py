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

from flowhcm.cli import KNOWN_TOP_COMMANDS, main

if __name__ == "__main__":
    argv = list(sys.argv[1:])
    if argv and not any(tok in KNOWN_TOP_COMMANDS for tok in argv if not tok.startswith("-")):
        if not any(tok in ("-h", "--help", "-V", "--version") for tok in argv):
            argv = ["attendance", "submit"] + argv
    raise SystemExit(main(argv))
