#!/usr/bin/env python3
"""Conservative editor for indexed UNI2 .pal palettes.

Default format: 20-byte header followed by 4-byte RGBA entries.
The fourth byte of every entry is preserved.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def load_mapping(path: Path) -> dict[int, tuple[int, int, int]]:
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read mapping: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("colors"), dict):
        raise ValueError('JSON must contain an object named "colors".')

    result: dict[int, tuple[int, int, int]] = {}
    for raw_index, raw_color in data["colors"].items():
        try:
            index = int(raw_index)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid palette index: {raw_index!r}") from exc

        if not isinstance(raw_color, str) or len(raw_color) != 7 or not raw_color.startswith("#"):
            raise ValueError(f"Index {index}: color must use #RRGGBB.")
        try:
            rgb_bytes = bytes.fromhex(raw_color[1:])
        except ValueError as exc:
            raise ValueError(f"Index {index}: invalid hexadecimal color.") from exc
        result[index] = (rgb_bytes[0], rgb_bytes[1], rgb_bytes[2])

    if not result:
        raise ValueError("The color map is empty.")
    return result


def apply_palette(
    source: Path,
    destination: Path,
    mapping_file: Path,
    header_size: int,
    channel_order: str,
) -> None:
    original = source.read_bytes()
    if header_size < 0 or header_size >= len(original):
        raise ValueError("Invalid header size.")

    entry_size = 4
    payload_size = len(original) - header_size
    if payload_size % entry_size:
        raise ValueError(
            f"File length {len(original)} is incompatible with header "
            f"{header_size} and 4-byte entries."
        )

    count = payload_size // entry_size
    mapping = load_mapping(mapping_file)
    invalid = sorted(i for i in mapping if i < 0 or i >= count)
    if invalid:
        raise ValueError(f"Indices outside palette range ({count} entries): {invalid}")

    channel_indices = {
        "RGBA": (0, 1, 2),
        "BGRA": (2, 1, 0),
        "ARGB": (1, 2, 3),
        "ABGR": (3, 2, 1),
    }[channel_order]

    output = bytearray(original)
    for index, rgb in mapping.items():
        offset = header_size + index * entry_size
        for channel, value in zip(channel_indices, rgb):
            output[offset + channel] = value

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output)

    # Verify header, size, untouched entries, and the non-RGB channel.
    written = destination.read_bytes()
    if len(written) != len(original) or written[:header_size] != original[:header_size]:
        raise RuntimeError("Header or file size changed unexpectedly.")

    for index in range(count):
        offset = header_size + index * entry_size
        if index not in mapping:
            if written[offset:offset + 4] != original[offset:offset + 4]:
                raise RuntimeError(f"Unexpected change at palette index {index}.")
        else:
            for channel in range(4):
                if channel not in channel_indices and written[offset + channel] != original[offset + channel]:
                    raise RuntimeError(f"Unexpected channel change at index {index}.")

    print(f"Created: {destination}")
    print(f"Palette entries: {count}")
    print(f"Edited indices: {len(mapping)}")
    print("Verified: header, size, untouched entries and alpha/unused channels preserved.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Apply an RGB index map to a UNI2 .pal file."
    )
    parser.add_argument("input", type=Path, help="Original PAL file.")
    parser.add_argument("mapping", type=Path, help="JSON file with index-to-color mapping.")
    parser.add_argument("-o", "--output", type=Path, default=Path("vatista-madoka.pal"))
    parser.add_argument("--header-size", type=int, default=20)
    parser.add_argument(
        "--channel-order",
        choices=("RGBA", "BGRA", "ARGB", "ABGR"),
        default="RGBA",
    )
    args = parser.parse_args()

    try:
        apply_palette(args.input, args.output, args.mapping, args.header_size, args.channel_order)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
