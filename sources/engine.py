"""Rules over word tokens, compiled to OpenType GSUB.

A pass is one lookup: it names the tokens it can see, then lists rules, and the first rule that fits wins.
A rule reads "a b > x y / left _ right".  {a b} is a set, 0 is nothing, UPPER names a class from SET.
Sets of the same length map item by item. Tokens a pass does not name are invisible to it, so a verb can look
straight past adjectives, adverbs and slots to its subject. Every token is a GDEF mark, which is what makes that work."""
import re
class Names(dict):
    "A dict whose keys treat a space and an underscore alike, so a rule can name 'n:bus_stop'."
    def __getitem__(s, k): return dict.__getitem__(s, k.replace(' ', '_'))
    def __setitem__(s, k, v): dict.__setitem__(s, k.replace(' ', '_'), v)
    def __contains__(s, k): return dict.__contains__(s, k.replace(' ', '_'))
class Engine:
    def __init__(e): e.glyph, e.SET, e.out, e.maps, e.n, e.order, e.seen, e.classes, e.missing = Names(), {}, [], {}, 0, [], {}, {}, set()
    def tok(e, *names):
        for n in names:
            if n not in e.glyph: e.glyph[n] = f'z{len(e.glyph):04d}'
        return names[0]
    def known(e, w):
        "A word the lists do not have drops out of a set, and the build names it."
        ok = w in e.SET or w in e.glyph
        if not ok and w[:2] != 'W:': e.missing.add(w)
        return ok
    def items(e, t):
        if t in e.SET: return e.SET[t]
        if t[0] == '{': return [x for w in t[1:-1].split(' ') if w and e.known(w) for x in e.items(w)]
        if t not in e.glyph: raise KeyError(t)
        return [t]
    def words(e, s): return re.findall(r'\{[^}]*\}|\S+', s)
    def cls(e, ts): g = list(dict.fromkeys(e.glyph[t] if t in e.glyph else t for t in ts)); return g[0] if len(g) == 1 else e.named(g)
    def named(e, g):
        "A class used in many rules is written once."
        k = tuple(g)
        if len(k) < 6: return '[' + ' '.join(k) + ']'
        if k not in e.classes: e.classes[k] = f'@C{len(e.classes)}'; e.order.append(f'{e.classes[k]} = [{" ".join(k)}];')
        return e.classes[k]
    def mapping(e, pairs):
        key = tuple(sorted((k, tuple(v)) for k, v in pairs.items()))
        if key not in e.maps:
            e.maps[key] = n = f'm{len(e.maps)}'; e.order.append(('lookup ' + n + ' useExtension {\n' + ''.join('  subtable;\n' * (i % 4000 == 3999) + f'  sub {a} by {" ".join(b)};\n' for i, (a, b) in enumerate(pairs.items())) + '} ' + n + ';'))   # one subtable holds 64 KB
        return e.maps[key]
    def raw(e, body, flag=''):
        "Add a lookup. A long word list is cut into several, because one subtable holds at most 64 KB."
        lines = body.splitlines(True)
        if len(lines) > 800 and ' lookup ' not in body and 'ignore ' not in body:
            for i in range(0, len(lines), 800): e.raw1(''.join(lines[i:i+800]), flag)
        else: e.raw1(body, flag)
    def raw1(e, body, flag): e.n += 1; n = f'k{e.n}'; e.order.append(f'lookup {n} useExtension {{\n{flag}{body}}} {n};'); e.out.append(n)
    def flag(e, see):
        g = tuple(sorted({e.glyph[t] for w in e.words(see) for t in e.items(w)}))
        if g not in e.seen: e.seen[g] = f'V{len(e.seen)}'; e.order.append(f'@{e.seen[g]} = [{" ".join(g)}];')
        return f'  lookupflag IgnoreBaseGlyphs UseMarkFilteringSet @{e.seen[g]};\n'
    def rule(e, r):
        try: return e._rule(r)
        except KeyError as x: raise SystemExit(f'unknown token {x} in: {r}')
    def _rule(e, r):
        body, _, ctx = r.partition(' / '); src, dst = (e.words(x) for x in body.split(' > ')); l, rt = re.split(r'(?:^|(?<=\s))_(?=\s|$)', ctx) if ctx else ('', '')
        parts = []
        for i, s in enumerate(src):
            a = e.items(s); d = (dst[i:i+1] if i < len(src)-1 else dst[i:]) or ['0']
            if d == ['=']: parts.append((a, None)); continue
            cols = [['drop'] if w == '0' else e.items(w) for w in d]
            for c in cols: assert len(c) in (1, len(a)), (r, len(c), len(a))
            parts.append((a, e.mapping({e.glyph[x]: [e.glyph[c[j if len(c) > 1 else 0]] for c in cols] for j, x in enumerate(a)})))
        if all(m is None for _, m in parts): return f'  ignore sub {" ".join(e.cls(e.items(w)) for w in e.words(l))} ' + ' '.join(e.cls(a) + "'" for a, _ in parts) + ' ' + ' '.join(e.cls(e.items(w)) for w in e.words(rt)) + ';\n'
        side = lambda s: ' '.join(e.cls(e.items(w)) for w in e.words(s))
        return f'  sub {side(l)} ' + ' '.join(e.cls(a) + "'" + (f' lookup {m}' if m else '') for a, m in parts) + f' {side(rt)};\n'
    def go(e, see, *rules):
        b = ''.join(e.rule(r) for r in rules)
        if b: e.raw(b, e.flag(see))
    def sorted(e):
        "Glyphs that belong to the same classes stand next to each other, so a class is stored as a few ranges."
        at = {g: [] for g in e.glyph.values()}
        for i, k in enumerate(sorted([*e.seen, *e.classes], key=len, reverse=True)):
            for g in k:
                if g in at: at[g].append(i)
        return sorted(at, key=lambda g: at[g])
    def digits(e, names):
        "Give each token a two-digit number, so that moving any token takes the same few lookups."
        e.base = b = int(len(names) ** .5) + 1; e.num = {t: divmod(i, b) for i, t in enumerate(names)}
        for k in ('hi', 'lo', 'HI', 'LO'): e.SET[k] = [f'{k}{i}' for i in range(b)]; e.tok(*e.SET[k])
        e.tok('hs', 'ls')
    def lift(e, names, see, *where):
        "Turn a token into its two digits, where it should move from."
        e.SET['_n'], e.SET['_h'], e.SET['_l'] = names, [f'hi{e.num[t][0]}' for t in names], [f'lo{e.num[t][1]}' for t in names]
        e.SET['_see'] = [t for w in e.words(see) for t in e.items(w)] + names; e.go('_see lo', *[f'_n > = / {w[1:]}' if w[0] == '!' else f'_n > _h _l / {w}' for w in where])
    def land(e, names, left=True):
        "Copy the digits to the slot marked hs ls, erase them at the source, and join them into the token again."
        for a, b, s in (('hi', 'HI', 'hs'), ('lo', 'LO', 'ls')): e.go(f'{a} {s}', *[f'{s} > {b}{i} / ' + (f'{a}{i} _' if left else f'_ {a}{i}') for i in range(e.base)]); e.go(a, f'{a} > 0')
        e.raw(''.join(f"  sub {e.glyph[f'HI{e.num[t][0]}']} {e.glyph[f'LO{e.num[t][1]}']} by {e.glyph[t]};\n" for t in names), e.flag('HI LO'))
    def fea(e, feature='calt'):
        bases = [g for t, g in e.glyph.items()]
        return 'languagesystem DFLT dflt;\nlanguagesystem latn dflt;\ntable GDEF { GlyphClassDef @BASE, , [' + ' '.join(bases) + '], ; } GDEF;\n' + '\n'.join(e.order) + f'\nfeature {feature} {{\n' + ''.join(f'  lookup {n};\n' for n in e.out) + f'}} {feature};\n'
