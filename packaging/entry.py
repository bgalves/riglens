"""Entry script used by PyInstaller (GUI subsystem, no console)."""

import sys
import traceback
from pathlib import Path

from riglens.app import main


def _log_crash() -> None:
    base = Path.home() / "AppData" / "Local" / "riglens"
    try:
        base.mkdir(parents=True, exist_ok=True)
        with (base / "riglens-crash.log").open("a", encoding="utf-8") as fh:
            fh.write(traceback.format_exc() + "\n")
    except OSError:
        pass


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        _log_crash()
        sys.exit(1)
