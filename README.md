# UNI2 Palette Scripts

Python tools for inspecting and editing indexed palette files used by
UNDER NIGHT IN-BIRTH II Sys:Celes.

## Requirements

- Python 3.10+
- No third-party dependencies

## Vatista PAL format

The supplied original Vatista palette is 1,176 bytes:

- 20-byte header
- 256 palette entries, 4 bytes each (RGBA)
- 132 bytes of trailing metadata

The editor preserves the header, trailing metadata, every unselected entry,
and the fourth byte of each selected entry.

The original user-provided file is stored at
\`assets/Vatista-original.pal\`.

## Generate a palette

From the repository root:

    python3 scripts/pal_edit.py assets/Vatista-original.pal palettes/madoka-v8-candidates.json --output build/Vatista-Madoka-V8-candidate.pal

No dependencies need to be installed.

## Mapping JSON

The mapping contains zero-based palette indices and RGB hex colors:

    {
      "description": "Experimental Madoka-inspired map",
      "colors": {
        "12": "#FFF4F4",
        "13": "#F6C8D2"
      }
    }

Change the JSON to refine the palette; do not edit the Python script for
ordinary color adjustments.

## Important: candidate mapping

The Madoka V8 mapping is still experimental. Its indices have not yet been
confirmed against each region in Vatista's diagnostic atlas. A palette index
may be shared by different body parts, effects, or animation frames. Do not
treat the current candidate map as a finished recolor.

The editor changes indexed palette colors; it does not infer sprite regions
or determine which indices belong to the dress, hair, skin, or accessories.

## Verification

After generation, the script checks that:

- The output size is unchanged.
- The 20-byte header is unchanged.
- The 132-byte trailing metadata is unchanged.
- Unselected palette entries are unchanged.
- The fourth byte of each selected RGBA entry is unchanged.
