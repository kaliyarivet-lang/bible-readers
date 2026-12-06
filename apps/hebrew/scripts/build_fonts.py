"""Build Sefaria-style Miqra Frank from Taamey Frank CLM Medium.

Font license: GPLv2 with the upstream font-embedding exception, explicitly
extended to this derivative. Corresponding source ships with the site.
"""
from pathlib import Path
from urllib.request import urlopen
from hashlib import sha256
from io import BytesIO
from copy import deepcopy
from array import array
import json, zipfile
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parents[1]
TEMP = ROOT / 'font-work'
OUT = ROOT / 'dist/assets/fonts'
SOURCE = ROOT / 'dist/assets/font-source'
LIC = ROOT / 'dist/licenses'
for path in (TEMP, OUT, SOURCE, LIC): path.mkdir(parents=True, exist_ok=True)
META = json.loads((ROOT / 'scripts/font-sources.json').read_text())
archive = TEMP / 'TaameyFrankCLM-source.zip'
if not archive.exists(): archive.write_bytes(urlopen(META['upstreamSourceUrl'], timeout=45).read())
blob = archive.read_bytes()
assert sha256(blob).hexdigest() == META['sourceArchiveSha256'], 'Upstream source archive changed'
with zipfile.ZipFile(BytesIO(blob)) as upstream:
    original = upstream.read('TTF/TaameyFrankCLM-Medium.ttf')
    upstream_license = upstream.read('LICENSE').decode()
assert sha256(original).hexdigest() == META['fontSha256'], 'Font is not the verified Sefaria font'

notice = '''\nMiqra Frank modifications, 2026-12-06:
Family renamed to Miqra Frank. Qamatz qatan is enlarged by 22% and
colored teal; hataf qamatz is enlarged by 14% and colored terracotta.
The hataf-qamatz/meteg ligature colors only the vowel; meteg retains
text foreground. Plain font retains the original outlines.
All OpenType shaping/positioning tables remain unchanged.
The upstream font-embedding exception is explicitly extended to these
modified fonts. This derivative is distributed under GPL version 2.
Corresponding source: /assets/font-source/miqra-frank-source.zip
'''
(LIC / 'taamey-frank-license.txt').write_text(upstream_license + notice)
font = TTFont(BytesIO(original))
preserved = {tag: font[tag].compile(font) for tag in ('GPOS', 'GSUB', 'GDEF')}
renamed = {1: 'Miqra Frank', 2: 'Regular', 3: 'MiqraFrank-Regular-1.0',
           4: 'Miqra Frank Regular', 6: 'MiqraFrank-Regular', 16: 'Miqra Frank', 17: 'Regular'}
for record in font['name'].names:
    if record.nameID in renamed: record.string = renamed[record.nameID].encode(record.getEncoding())
    elif record.nameID == 13: record.string = (record.toUnicode() + notice).encode(record.getEncoding())
font.save(OUT / 'miqra-hebrew-plain.ttf')
order = list(font.getGlyphOrder())
layers = {}

def add_layer(name, glyph, original_name, factor=1.0):
    glyph = deepcopy(glyph)
    glyph.recalcBounds(font['glyf'])
    cx, cy = (glyph.xMin + glyph.xMax) / 2, (glyph.yMin + glyph.yMax) / 2
    pen = TTGlyphPen(font.getGlyphSet())
    transform = TransformPen(pen, (factor, 0, 0, factor, cx * (1-factor), cy * (1-factor)))
    glyph.draw(transform, font['glyf'])
    font['glyf'][name] = pen.glyph()
    font['hmtx'][name] = font['hmtx'][original_name]
    order.append(name)
    return name

for codepoint, factor, color_index in ((0x05C7, 1.22, 0), (0x05B3, 1.14, 1)):
    name = font.getBestCmap()[codepoint]
    layer = add_layer(name + '.miqraColor', font['glyf'][name], name, factor)
    layers[name] = [(layer, color_index)]

def contour_subset(glyph, indexes):
    """Separate a source ligature's outlines without changing its positioning."""
    coordinates, ends, flags = glyph.getCoordinates(font['glyf'])
    result = Glyph()
    result.numberOfContours = len(indexes)
    result.coordinates = GlyphCoordinates()
    result.flags = array('B')
    result.endPtsOfContours = []
    for index in indexes:
        start = 0 if index == 0 else ends[index - 1] + 1
        end = ends[index] + 1
        result.coordinates.extend(coordinates[start:end])
        result.flags.extend(flags[start:end])
        result.endPtsOfContours.append(len(result.coordinates) - 1)
    result.program = Program()
    result.program.fromBytecode([])
    return result

# U+05B3 + joiner + meteg becomes one ligature in this font. Its contour 1
# is the rectangular meteg; 0, 2, 3 form the vowel. Keep meteg uncolored.
ligature_name = 'hatafqamats_meteg'
ligature = font['glyf'][ligature_name]
assert ligature.numberOfContours == 4
vowel = contour_subset(ligature, [0, 2, 3])
meteg = contour_subset(ligature, [1])
colored = add_layer(ligature_name + '.miqraVowel', vowel, ligature_name, 1.14)
foreground = add_layer(ligature_name + '.miqraMeteg', meteg, ligature_name)
layers[ligature_name] = [(colored, 1), (foreground, 0xFFFF)]
font.setGlyphOrder(order)
font['COLR'] = buildCOLR(layers, version=0, glyphMap=font.getReverseGlyphMap())
def rgba(value): return tuple(int(value[i:i+2],16)/255 for i in (0,2,4)) + (1.0,)
font['CPAL'] = buildCPAL([[rgba('087f74'),rgba('ba542f')],[rgba('69d9c5'),rgba('f1aa7d')]])
font.save(OUT / 'miqra-hebrew-color.ttf')
for file in ('miqra-hebrew-color.ttf','miqra-hebrew-plain.ttf'):
    result = TTFont(OUT / file)
    for tag, table in preserved.items():
        assert result[tag].compile(result) == table, (file,tag,'shaping changed')

# Full upstream editable FontForge source plus exact modification script.
with zipfile.ZipFile(SOURCE/'miqra-frank-source.zip','w',zipfile.ZIP_DEFLATED) as bundle:
    bundle.writestr('upstream/TaameyFrankCLM.zip',blob)
    bundle.write(__file__,'scripts/build_fonts.py')
    bundle.write(ROOT/'scripts/font-sources.json','scripts/font-sources.json')
    bundle.write(LIC/'GPL-2.0.txt','dist/licenses/GPL-2.0.txt')
    bundle.write(LIC/'taamey-frank-license.txt','dist/licenses/taamey-frank-license.txt')
    bundle.writestr('README.txt','''Miqra Frank corresponding source
Install Python 3 and fontTools. Extract this archive. Copy the nested
upstream/TaameyFrankCLM.zip to font-work/TaameyFrankCLM-source.zip.
Run: python scripts/build_fonts.py
The upstream archive includes editable FontForge SFD sources and the
byte-identical Taamey Frank Medium TTF used by Sefaria. The script modifies
that TTF while retaining all shaping tables, and emits both fonts.
These fonts are GPLv2 with the included font-embedding exception.
''')
print('Built Sefaria-style Miqra Frank; original shaping tables preserved.')
print('Colored glyphs:', ', '.join(layers))
