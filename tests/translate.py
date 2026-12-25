"""Shape English with the font and print the Spanish. translate.py "I am tired." | translate.py file.tsv | -t "..." traces the passes."""
import sys, os, json
import uharfbuzz as hb
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
class Font:
    def __init__(s, path=R + '/fonts/LinguaFranklin.ttf'):
        from fontTools.ttLib import TTFont
        f = TTFont(path); s.order = f.getGlyphOrder(); s.ch = {}
        for c, n in sorted(f.getBestCmap().items(), reverse=True): s.ch[n] = chr(c)
        s.font = hb.Font(hb.Face(hb.Blob.from_file_path(path))); s.names = []
        if os.path.exists(R + '/proofs/tokens.json'): s.names = json.load(open(R + '/proofs/tokens.json'))
    def text(s, t, trace=False):
        b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); last = [None]
        if trace:
            def msg(m):
                if m.startswith('end lookup'):
                    x = [(s.names[i.codepoint] or s.ch.get(s.order[i.codepoint], '?')) for i in b.glyph_infos]; x = ' '.join(w for w in x if w not in ('drop', 'pa0', 'ds0', 'av0', 'as1', 'as2', 'cd0', 'cs0', 'ns0', 'sl0', 'su0', 'px0', 'cap') or '-tt' in sys.argv)
                    if x != last[0]: print(m.split()[2], x); last[0] = x
                return True
            b.set_message_func(msg)
        hb.shape(s.font, b, {}); return ''.join(s.ch.get(s.order[i.codepoint], '') for i in b.glyph_infos)
def tuning():
    import glob
    return [l.split('\t')[0].strip() for f in sorted(glob.glob(R + '/tests/tuning*')) for l in open(f, encoding='utf-8')]
if __name__ == '__main__':
    F = Font(); a = [x for x in sys.argv[1:] if x not in ('-t', '-tt')]
    if a[0].endswith(('.tsv', '.txt')):
        for l in open(a[0], encoding='utf-8'):
            en = l.rstrip('\n').split('\t')[0]
            if en: print(en, '→', F.text(en))
    else:
        for x in a: print(x, '→', F.text(x, len(a) < len(sys.argv) - 1))
