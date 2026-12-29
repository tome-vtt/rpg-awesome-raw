"""Check the published icon contract, font data, CSS and local gallery."""
from pathlib import Path
import sys
import json
import re
import struct
import xml.etree.ElementTree as ET
from fontTools.ttLib import TTFont
from build_font import registry, ROOT

def require(ok, context):
    if not ok:
        raise ValueError(context)

def css_codes(css):
    out={}
    for selectors, text in re.findall(r'([^{}]+)\{\s*content:\s*"([^"]+)"',css):
        names = re.findall(r'[.]ra-([a-z0-9-]+):before',selectors)
        for n in names:
            require(n not in out, 'duplicate selector '+n)
            out[n]=int(text[1:],16) if text.startswith('\\') else ord(text)
    return out

def main(kit):
    items = registry()
    expected = {n:int(i['code'],16) for i in items for n in [i['name'],*i['aliases']]}
    original = json.loads((ROOT/'compatibility.json').read_text(encoding='utf8'))
    require(len(original)==496 and len(set(original.values()))==495,'unexpected baseline')
    for n,cp in original.items():
        require(expected.get(n)==int(cp,16),'changed existing icon '+n)
    require(all(cp>=0xeb00 for n,cp in expected.items() if n not in original),'new code outside range')
    for name in ('rpg-awesome.css','rpg-awesome.min.css'):
        actual=css_codes((kit/'css'/name).read_text(encoding='utf-8-sig'))
        require(actual==expected,name+' mismatch '+str(set(actual.items())^set(expected.items()))[:200])
    names={int(i['code'],16):i['name'] for i in items}
    f=kit/'fonts/rpgawesome-webfont'
    for kind in ('ttf','woff','woff2'):
        font=TTFont(f.with_suffix('.'+kind))
        cmap=font.getBestCmap()
        require({cp:n for cp,n in cmap.items() if cp>=0xe000}==names,kind+' names')
        for n in names.values():
            glyph=font['glyf'][n]
            require(glyph.numberOfContours>0 and -64<=glyph.yMin<glyph.yMax<=960 and
                    0<=glyph.xMin<glyph.xMax<=1024 and font['hmtx'][n][0]==1024,kind+' '+n)
    eot=f.with_suffix('.eot').read_bytes()
    ttf=f.with_suffix('.ttf').read_bytes()
    require(struct.unpack_from('<II',eot)==(len(eot),len(ttf)) and eot.endswith(ttf),'embedded font data')
    svg=ET.parse(f.with_suffix('.svg'))
    require({i.get('glyph-name') for i in svg.findall('.//{*}glyph') if i.get('d')}==set(names.values()),'SVG set')
    demo=(kit/'demo/icons.js').read_text(encoding='utf8')
    require(json.loads(demo.split('=',1)[1].strip().rstrip(';'))==items,'gallery data')
    print(len(items),'glyphs and',len(expected),'CSS names passed. All original codepoints match.')

if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'Rpg-Awesome')
