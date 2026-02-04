from fontTools.ttLib import TTFont
from fontTools import subset, merge

import os

# Use project assets/fonts after repository re-org
here = os.path.dirname(__file__)
root_dir = os.path.dirname(here)
fonts_dir = os.path.join(root_dir, "assets", "fonts")

file1, file2 = os.path.join(fonts_dir, "Symbola.ttf"), os.path.join(fonts_dir, "MiSans-Demibold.ttf")
fileoutput = os.path.join(root_dir, "artifacts", "fonts", "output.ttf")


def _check_sfnt(path: str) -> None:
    """Quick check that the file at `path` looks like an sfnt font.

    This reads the first 4 bytes and ensures they match known sfnt
    signatures (TrueType, OpenType/CFF, or TTC). If not, raises
    ValueError with a readable message so the user can inspect the file.
    """
    with open(path, "rb") as fh:
        sig = fh.read(4)
    # Valid sfnt signatures: 0x00010000, 'OTTO' (CFF), 'ttcf' (collection)
    if sig not in (b"\x00\x01\x00\x00", b"OTTO", b"ttcf"):
        raise ValueError(
            f"File '{path}' does not appear to be a TrueType/OpenType font (header={sig!r}).\n"
            "It may be an HTML page or other text file saved to the .ttf path.\n"
            "Run: `file {path}` or `head -c 64 {path} | sed -n '1,6p'` to inspect the file contents."
        )


_check_sfnt(file1)
_check_sfnt(file2)

font = TTFont(file1)
font2 = TTFont(file2)

gtab = font.getGlyphOrder()
gtab2 = font2.getGlyphOrder()

us = {}
for cmap in font['cmap'].tables:
    if cmap.isUnicode():
        us.update(cmap.cmap.items())
us2 = {}
for cmap2 in font2['cmap'].tables:
    if cmap2.isUnicode():
        us2.update(cmap2.cmap.items())

codes = []
for k in us.keys():
	if k not in us2.keys():
		codes.append(us[k])

options = subset.Options()
subsetter = subset.Subsetter(options)
subsetter.populate(glyphs=codes)
subsetter.subset(font)
subset.save_font(font, "ttf2notin1.ttf", options) 

m = merge.Merger()
mt = m.merge([file2, "ttf2notin1.ttf"])
mt.save(fileoutput)
