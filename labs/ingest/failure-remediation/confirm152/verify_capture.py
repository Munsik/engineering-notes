"""Run the frozen checks with the experiment root imported from the pinned protocol."""
import argparse
from pathlib import Path

import verify
from protocol import HERE, LAB

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', type=Path, default=HERE / 'captures')
    args = parser.parse_args()
    # The pre-registered validator refers to LAB without importing it.
    # Keep all five hashed inputs untouched, including the original validator.
    verify.LAB = LAB
    verify.verify(args.output)
