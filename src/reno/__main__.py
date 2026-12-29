"""Entry point for `python -m reno` and the stand-alone build."""

import sys

from reno.cli import main

if __name__ == "__main__":
    sys.exit(main())
