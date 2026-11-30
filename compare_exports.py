"""Verify that an exported artifact preserved the exact bytes of its source."""

import argparse
import hashlib
import sys
from pathlib import Path


def compare(original, exported):
    original_hash = hashlib.sha256()
    exported_hash = hashlib.sha256()
    original_size = exported_size = 0
    first_difference = None

    while True:
        left = original.read(65536)
        right = exported.read(65536)
        if not left and not right:
            break
        if first_difference is None and left != right:
            shared = min(len(left), len(right))
            difference = next((i for i in range(shared) if left[i] != right[i]), shared)
            first_difference = original_size + difference
        original_hash.update(left)
        exported_hash.update(right)
        original_size += len(left)
        exported_size += len(right)

    print(f"Original  {original_hash.hexdigest()}  {original_size} bytes")
    print(f"Export    {exported_hash.hexdigest()}  {exported_size} bytes")
    if first_difference is None:
        print("Files match byte for byte.")
        return 0
    print(f"First difference at byte offset {first_difference} (counting from zero).")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("exported", type=Path)
    args = parser.parse_args()
    try:
        with args.original.open("rb") as original, args.exported.open("rb") as exported:
            return compare(original, exported)
    except OSError as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
