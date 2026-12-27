# UNI2 Palette Scripts

Python tools for editing indexed palette files used by UNDER NIGHT IN-BIRTH II Sys:Celes.

## Requirements

- Python 3.10+
- No third-party dependencies

## Generate a palette

    python3 scripts/pal_edit.py original.pal palettes/madoka-v8-candidates.json --output vatista-madoka-v8.pal

The script defaults to a 20-byte header and 4-byte RGBA entries. Confirm those
assumptions against the source PAL file; override them with --header-size and
--channel-order when necessary.

## Mapping JSON

The mapping contains zero-based palette indices and RGB hex colors:

    {
      "description": "Experimental Madoka-inspired map",
      "colors": {
        "12": "#FFF4F4",
        "13": "#F6C8D2"
      }
    }

Only the three color channels are changed. The fourth channel is preserved.
The script validates index bounds and verifies the output structure.

## Important

The included Madoka V8 map is experimental. Palette indices have not yet been
verified as belonging exclusively to particular body parts. An index may be
shared by hair, skin, clothing, effects, or animation frames. Test in-game and
refine the JSON mapping using the diagnostic atlas. Do not treat candidate
indices as confirmed semantic regions.

The tool edits palette data; it does not automatically identify sprite regions.
