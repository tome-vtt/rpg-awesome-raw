"""Build the sibling Rpg-Awesome package from a stable codepoint registry."""
from pathlib import Path
import argparse
from io import BytesIO
import json
import re
import struct
import xml.etree.ElementTree as ET

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
FAMILY = 'RPG Awesome Tome'
LICENSE = 'SIL Open Font License 1.1'
CREDIT = 'Copyright (c) 2014, Daniela Howe and RPG Awesome contributors'
VERSION = 'Version 1.101'


def registry():
    icons = json.loads((ROOT / 'icons.json').read_text(encoding='utf8'))
    names = set()
    codes = set()
    files = set()
    for icon in icons:
        for name in [icon['name'], *icon['aliases']]:
            if not re.fullmatch('[a-z0-9-]+', name) or name in names:
                raise ValueError(name)
            names.add(name)
        code = int(icon['code'], 16)
        if not 0xe000 <= code <= 0xf8ff or code in codes:
            raise ValueError(icon)
        codes.add(code)
        file = icon['file']
        if not re.fullmatch('[a-z0-9-]+[.]svg', file) or file in files:
            raise ValueError(file)
        files.add(file)
    if files != {p.name for p in (ROOT / 'Font').glob('*.svg')}:
        raise ValueError('SVG files and icons.json differ')
    return icons


def outline(item):
    svg = ET.parse(ROOT / 'Font' / item['file']).getroot()
    if svg.get('viewBox') != '0 0 1024 1024' or len(svg) != 1 or not svg[0].tag.endswith('}path'):
        raise ValueError(item)
    if 'transform' in svg.attrib or 'transform' in svg[0].attrib:
        raise ValueError('Flatten transforms in ' + item['file'])
    pen = TTGlyphPen(None)
    parse_path(svg[0].attrib['d'], TransformPen(Cu2QuPen(pen, 0.6), (1, 0, 0, -1, 0, 960)))
    glyph = pen.glyph()
    glyph.recalcBounds(None)
    if not glyph.numberOfContours or min(glyph.xMin, glyph.yMin + 64) < 0 or max(glyph.xMax, glyph.yMax + 64) > 1024:
        raise ValueError('Empty or clipped glyph ' + item['name'])
    return glyph


def make_font(items):
    builder = FontBuilder(1024, isTTF=True)
    glyphs = {name: TTGlyphPen(None).glyph() for name in ['.notdef', 'uni0000', 'uni0001', 'space']}
    cmap = {0: 'uni0000', 1: 'uni0001', 32: 'space'}
    metrics = {'.notdef': (1024, 0), 'uni0000': (0, 0), 'uni0001': (0, 0), 'space': (512, 0)}
    for item in items:
        name = item['name']
        glyphs[name] = outline(item)
        metrics[name] = 1024, glyphs[name].xMin
        cmap[int(item['code'], 16)] = name
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=960, descent=-64)
    builder.setupNameTable(dict(familyName=FAMILY, styleName='Regular', fullName=FAMILY,
        psName='RPGAwesomeTome-Regular', uniqueFontIdentifier=FAMILY+' '+VERSION,
        version=VERSION, copyright=CREDIT, licenseDescription=LICENSE,
        licenseInfoURL='https://openfontlicense.org/', vendorURL='https://github.com/tome-vtt/Rpg-Awesome'))
    builder.setupOS2(sTypoAscender=960, sTypoDescender=-64, usWinAscent=960, usWinDescent=64, fsType=0)
    builder.setupPost()
    builder.setupMaxp()
    builder.font['head'].created = builder.font['head'].modified = 3850070400
    builder.font['head'].fontRevision = 1.101
    stream = BytesIO()
    builder.save(stream)
    return stream.getvalue()


def eot(ttf):
    # Legacy uncompressed EOT 0x20001 header, UTF-16LE name strings and root string.
    font = TTFont(BytesIO(ttf))
    table = font['OS/2']
    header = bytearray(82)
    struct.pack_into('<II', header, 4, len(ttf), 0x20001)
    header[26] = 1
    struct.pack_into('<IHH', header, 28, table.usWeightClass, table.fsType, 0x504c)
    struct.pack_into('<IIII', header, 36, *[getattr(table, 'ulUnicodeRange'+str(i)) for i in range(1,5)])
    struct.pack_into('<I', header, 60, font['head'].checkSumAdjustment)
    for part in (FAMILY, 'Regular', VERSION, FAMILY):
        data = part.encode('utf-16le')
        header.extend(struct.pack('<H', len(data)) + data + b'\0\0')
    header.extend(b'\0\0')
    struct.pack_into('<I', header, 0, len(header)+len(ttf))
    return bytes(header)+ttf


def legacy_svg(ttf, items):
    glyphs = TTFont(BytesIO(ttf)).getGlyphSet()
    parts = ['<svg xmlns="http://www.w3.org/2000/svg">', f'<metadata>{CREDIT}. {LICENSE}</metadata>',
             '<defs><font id="rpg-awesome" horiz-adv-x="1024">',
             f'<font-face font-family="{FAMILY}" units-per-em="1024" ascent="960" descent="-64"/>',
             '<missing-glyph horiz-adv-x="1024"/><glyph unicode="&#x20;" horiz-adv-x="512"/>']
    for item in items:
        pen = SVGPathPen(glyphs)
        glyphs[item['name']].draw(pen)
        parts.append('<glyph unicode="&#x{};" glyph-name="{}" d="{}"/>'.format(item['code'],item['name'],pen.getCommands()))
    return '\n'.join(parts+['</font></defs></svg>', ''])


def styles(kit, items):
    variables = kit/'scss/_variables.scss'
    prefix = variables.read_text(encoding='utf8').split('$ra-var-icon-')[0]
    rules = ['// Generated from rpg-awesome-raw/icons.json\n']
    for item in items:
        key = '$ra-var-icon-'+item['name']
        prefix += key + ": '\\" + item['code'] + "';\n"
        selectors = ['.#{$ra-css-prefix}-'+n+':before' for n in [*item['aliases'],item['name']]]
        rules.append(',\n'.join(selectors)+' {\n  content: '+key+';\n}\n')
    variables.write_text(prefix,encoding='utf8')
    (kit/'scss/_icons.scss').write_text('\n'.join(rules),encoding='utf8')
    (kit/'demo/icons.js').write_text('window.icons = '+json.dumps(items, separators=(',',':'))+';\n', encoding='utf8')


def build(kit):
    if not (kit/'scss/_variables.scss').is_file():
        raise ValueError('Expected a checkout of Rpg-Awesome')
    items = registry()
    data = make_font(items)
    out = kit/'fonts/rpgawesome-webfont'
    out.with_suffix('.ttf').write_bytes(data)
    for kind in ('woff','woff2'):
        font = TTFont(BytesIO(data),recalcTimestamp=False)
        font.flavor = kind
        font.save(out.with_suffix('.'+kind))
    out.with_suffix('.eot').write_bytes(eot(data))
    out.with_suffix('.svg').write_text(legacy_svg(data,items), encoding='utf8')
    styles(kit,items)
    print('Built',len(items),'glyphs in',kit)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kit',type=Path,nargs='?',default=ROOT.parent/'Rpg-Awesome')
    build(parser.parse_args().kit)
