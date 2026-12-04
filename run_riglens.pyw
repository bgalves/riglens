# Launcher sem consola para duplo-clique (pythonw).
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from riglens.app import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
