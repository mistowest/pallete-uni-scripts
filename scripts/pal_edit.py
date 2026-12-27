#!/usr/bin/env python3
"""Edit indexed UNI2 PAL files while preserving their headers and metadata.

Vatista's supplied file layout:
- 20-byte header
- 256 RGBA palette entries (4 bytes each)
- 132-byte trailing metadata

The header, trailing metadata, unselected entries, and fourth channel are preserved.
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
            rgb = bytes.fromhex(raw_color[1:])
        except ValueError as exc:
            raise ValueError(f"Index {index}: invalid hexadecimal color.") from exc
        result[index] = (rgb[0], rgb[1], rgb[2])

    if not result:
        raise ValueError("The color map is empty.")
    return result


def apply_palette(
    source: Path,
    destination: Path,
    mapping_file: Path,
    header_size: int,
    entry_count: int,
    channel_order: str,
) -> None:
    original = source.read_bytes()
    entry_size = 4
    palette_end = header_size + entry_count * entry_size

    if header_size < 0 or entry_count <= 0 or palette_end > len(original):
        raise ValueError(
            f"Invalid layout: header={header_size}, entries={entry_count}, "
            f"file size={len(original)}."
        )

    mapping = load_mapping(mapping_file)
    invalid = sorted(index for index in mapping if index < 0 or index >= entry_count)
    if invalid:
        raise ValueError(
            f"Palette indices outside 0..{entry_count - 1}: {invalid}"
        )

    # The byte offsets containing RGB depend on the channel order.
    rgb_channels = {
        "RGBA": (0, 1, 2),
        "BGRA": (2, 1, 0),
        "ARGB": (1, 2, 3),
        "ABGR": (3, 2, 1),
    }[channel_order]

    output = bytearray(original)
    for index, rgb in mapping.items():
        offset = header_size + index * entry_size
        for channel, value in zip(rgb_channels, rgb):
            output[offset + channel] = value

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output)

    # Verify every byte outside the selected RGB channels remains identical.
    written = destination.read_bytes()
    if len(written) != len(original):
        raise RuntimeError("Output size changed unexpectedly.")
    if written[:header_size] != original[:header_size]:
        raise RuntimeError("PAL header changed unexpectedly.")
    if written[palette_end:] != original[palette_end:]:
        raise RuntimeError("Trailing PAL metadata changed unexpectedly.")

    mapped = set(mapping)
    for index in range(entry_count):
        offset = header_size + index * entry_size
        if index not in mapped:
            if written[offset:offset + entry_size] != original[offset:offset + entry_size]:
                raise RuntimeError(f"Unexpected modification at palette index {index}.")
        else:
            for channel in range(entry_size):
                if channel not in rgb_channels and written[offset + channel] != original[offset + channel]:
                    raise RuntimeError(f"Unexpected non-RGB channel change at index {index}.")

    print(f"Created: {destination}")
    print(f"File size: {len(written)} bytes")
    print(f"Palette entries: {entry_count}")
    print(f"Edited indices: {len(mapping)}")
    print(f"Preserved trailing metadata: {len(original) - palette_end} bytes")
    print("Verification passed: header, metadata, untouched entries and fourth channel preserved.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Apply an RGB index map to a UNI2 .pal file."
    )
    parser.add_argument("input", type=Path, help="Original PAL file.")
    parser.add_argument("mapping", type=Path, help="JSON file with index-to-color mapping.")
    parser.add_argument("-o", "--output", type=Path, default=Path("vatista-madoka.pal"))
    parser.add_argument("--header-size", type=int, default=20)
    parser.add_argument("--entry-count", type=int, default=256)
    parser.add_argument(
        "--channel-order",
        choices=("RGBA", "BGRA", "ARGB", "ABGR"),
        default="RGBA",
    )
    args = parser.parse_args()

    try:
        apply_palette(
            args.input,
            args.output,
            args.mapping,
            args.header_size,
            args.entry_count,
            args.channel_order,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
