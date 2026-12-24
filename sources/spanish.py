"""Spanish word forms: verbs for five persons (no vosotros), noun plurals and adjective agreement."""
import re
P = ['1s', '2s', '3s', '1p', '3p']
END = {'ar': dict(pres='o as a amos an', pret='é aste ó amos aron', impf='aba abas aba ábamos aban', ger='ando', pp='ado', sub='e es e emos en'),
       'er': dict(pres='o es e emos en', pret='í iste ió imos ieron', impf='ía ías ía íamos ían', ger='iendo', pp='ido', sub='a as a amos an'),
       'ir': dict(pres='o es e imos en', pret='í iste ió imos ieron', impf='ía ías ía íamos ían', ger='iendo', pp='ido', sub='a as a amos an')}
FUT, COND = 'é ás á emos án'.split(), 'ía ías ía íamos ían'.split()
CHANGE = {'ie': 'e', 'ue': 'o', 'i': 'e', 'uu': 'u'}
W = lambda s: s.split()
IRR = {
 'ser': dict(pres=W('soy eres es somos son'), pret=W('fui fuiste fue fuimos fueron'), impf=W('era eras era éramos eran'), ger='siendo', imp='sé', sub2='seas'),
 'ir': dict(pres=W('voy vas va vamos van'), pret=W('fui fuiste fue fuimos fueron'), impf=W('iba ibas iba íbamos iban'), ger='yendo', imp='ve', sub2='vayas'),
 'estar': dict(pres=W('estoy estás está estamos están'), strong='estuv', imp='está', sub2='estés'),
 'haber': dict(pres=W('he has ha hemos han'), strong='hub', fut='habr'),
 'tener': dict(yo='tengo', ch='ie', strong='tuv', fut='tendr', imp='ten'), 'venir': dict(yo='vengo', ch='ie', strong='vin', fut='vendr', imp='ven', ger='viniendo'),
 'poner': dict(yo='pongo', strong='pus', fut='pondr', imp='pon', pp='puesto'), 'salir': dict(yo='salgo', fut='saldr', imp='sal'),
 'hacer': dict(yo='hago', strong='hic', fut='har', imp='haz', pp='hecho'), 'decir': dict(yo='digo', ch='i', strong='dij', fut='dir', imp='di', pp='dicho'),
 'poder': dict(ch='ue', strong='pud', fut='podr', ger='pudiendo'), 'querer': dict(ch='ie', strong='quis', fut='querr'), 'saber': dict(yo='sé', strong='sup', fut='sabr', sub2='sepas'),
 'dar': dict(yo='doy', pret=W('di diste dio dimos dieron'), sub2='des'), 'ver': dict(yo='veo', pret=W('vi viste vio vimos vieron'), impf=W('veía veías veía veíamos veían'), pp='visto', sub2='veas'),
 'traer': dict(yo='traigo', strong='traj', ger='trayendo', pp='traído'), 'oír': dict(pres=W('oigo oyes oye oímos oyen'), pret=W('oí oíste oyó oímos oyeron'), ger='oyendo', pp='oído', imp='oye', sub2='oigas', fut='oir'),
 'caer': dict(yo='caigo', pret=W('caí caíste cayó caímos cayeron'), ger='cayendo', pp='caído'), 'leer': dict(pret=W('leí leíste leyó leímos leyeron'), ger='leyendo', pp='leído'), 'creer': dict(pret=W('creí creíste creyó creímos creyeron'), ger='creyendo', pp='creído'),
 'reír': dict(pres=W('río ríes ríe reímos ríen'), pret=W('reí reíste rió reímos rieron'), ger='riendo', pp='reído', imp='ríe', sub2='rías', fut='reir'),
 'sonreír': dict(pres=W('sonrío sonríes sonríe sonreímos sonríen'), pret=W('sonreí sonreíste sonrió sonreímos sonrieron'), ger='sonriendo', pp='sonreído', imp='sonríe', sub2='sonrías', fut='sonreir'),
 'conducir': dict(strong='conduj'), 'traducir': dict(strong='traduj'), 'abrir': dict(pp='abierto'), 'cubrir': dict(pp='cubierto'), 'descubrir': dict(pp='descubierto'), 'resolver': dict(ch='ue', pp='resuelto'), 'confiar': dict(pres=W('confío confías confía confiamos confían'), imp='confía', sub2='confíes'), 'esquiar': dict(pres=W('esquío esquías esquía esquiamos esquían'), imp='esquía', sub2='esquíes'), 'graduar': dict(pres=W('gradúo gradúas gradúa graduamos gradúan'), imp='gradúa', sub2='gradúes'), 'escribir': dict(pp='escrito'), 'romper': dict(pp='roto'), 'volver': dict(ch='ue', pp='vuelto'), 'devolver': dict(ch='ue', pp='devuelto'), 'morir': dict(ch='ue', pp='muerto'),
 'enviar': dict(pres=W('envío envías envía enviamos envían'), imp='envía', sub2='envíes'), 'construir': dict(pres=W('construyo construyes construye construimos construyen'), pret=W('construí construiste construyó construimos construyeron'), ger='construyendo', imp='construye', sub2='construyas'),
 'oler': dict(pres=W('huelo hueles huele olemos huelen'), imp='huele', sub2='huelas'), 'continuar': dict(pres=W('continúo continúas continúa continuamos continúan'), imp='continúa', sub2='continúes')}
CH = {}
for k, vs in {'ie': 'hervir advertir sugerir negar regar convertir cerrar pensar empezar despertar sentar perder entender encender preferir sentir recomendar divertir mentir nevar calentar', 'ue': 'morder resolver sonar reprobar dormir encontrar costar mostrar contar recordar almorzar soñar mover doler acostar probar llover volar colgar', 'i': 'rendir perseguir elegir pedir servir repetir seguir vestir despedir conseguir medir', 'uu': 'jugar'}.items():
    for v in vs.split(): CH[v] = k
def bend(stem, ch):
    a = CHANGE[ch]; i = stem.rfind(a); return stem[:i] + {'uu': 'ue'}.get(ch, ch) + stem[i+1:]
def hard(stem, inf, e):
    "Keep the sound of the last consonant before an e."
    if inf[-2:] == 'ar' and e[0] in 'eé':
        for a, b in (('c', 'qu'), ('g', 'gu'), ('z', 'c')):
            if stem.endswith(a): return stem[:-1] + b
    return stem
def verb(inf):
    if re.search('[^gq]uir$', inf) and inf not in IRR: b = inf[:-3]; IRR[inf] = dict(pres=[b+x for x in W('uyo uyes uye uimos uyen')], pret=[b+x for x in W('uí uiste uyó uimos uyeron')], ger=b+'uyendo', imp=b+'uye', sub2=b+'uyas')
    I = IRR.get(inf, {}); ch = I.get('ch') or CH.get(inf); c = inf[-2:].replace('í', 'i'); s = inf[:-2]; E = END[c]; b = bend(s, ch) if ch else s; out = {'inf': inf}
    pres = I.get('pres') or [(b if i != 3 else s) + e for i, e in enumerate(W(E['pres']))]
    if 'pres' not in I:
        yo = b + 'o'
        if re.search('g[ei]r$', inf): yo = b[:-1] + 'jo'
        elif inf.endswith('guir'): yo = b[:-2] + 'go'
        elif re.search('[aeou]c[ei]r$', inf): yo = b[:-1] + 'zco'
        pres[0] = I.get('yo', yo)
    out |= {f'pres{p}': x for p, x in zip(P, pres)}
    if 'pret' in I: pret = I['pret']
    elif 'strong' in I:
        t = I['strong']; pret = [t+'e', t+'iste', t+'o', t+'imos', t+('eron' if t[-1] == 'j' else 'ieron')]
        if t == 'hic': pret[2] = 'hizo'
    else:
        w = s
        if c == 'ir' and ch: i = s.rfind(CHANGE[ch]); w = s[:i] + {'e': 'i', 'o': 'u'}[CHANGE[ch]] + s[i+1:]
        pret = [(w if i in (2, 4) else hard(s, inf, e)) + e for i, e in enumerate(W(E['pret']))]
    out |= {f'pret{p}': x for p, x in zip(P, pret)} | {f'impf{p}': x for p, x in zip(P, I.get('impf') or [s + e for e in W(E['impf'])])}
    f = I.get('fut', inf); out |= {f'fut{p}': f + e for p, e in zip(P, FUT)} | {f'cond{p}': f + e for p, e in zip(P, COND)}
    g = s
    if c == 'ir' and ch and 'ger' not in I: i = s.rfind(CHANGE[ch]); g = s[:i] + {'e': 'i', 'o': 'u'}[CHANGE[ch]] + s[i+1:]
    out['ger'], out['pp'] = I.get('ger', g + E['ger']), I.get('pp', s + E['pp'])
    out |= {'ppfs': out['pp'][:-1] + 'a', 'ppmp': out['pp'] + 's', 'ppfp': out['pp'][:-1] + 'as'}; out['imp'] = I.get('imp', pres[2]); yo = pres[0][:-1] if 'yo' in I or c != 'ar' else b
    out['sub2'] = I.get('sub2', hard(yo, inf, 'e') + W(E['sub'])[1]); out['impc'] = stress(out['imp']); z = out['sub2'][:-1]
    plain = lambda w: ''.join(dict(zip('áéíóú', 'aeiou')).get(x, x) for x in w); we = hard(g if ch and c == 'ir' and 'ger' not in I else s, inf, 'e') + W(E['sub'])[3] if ch and 'yo' not in I and 'sub2' not in I else plain(z) + 'mos'
    out |= {'subj1s': z, 'subj2s': z + 's', 'subj3s': z, 'subj1p': {'oler': 'olamos'}.get(inf, we), 'subj3p': z + 'n'}; return out
def stress(w):
    "An imperative that takes a pronoun keeps its stress: ayuda, ayúdame."
    if re.search('[áéíóú]', w): return w
    v = re.sub('qu|gu(?=[eiéí])', '··', w); nuc = [m.start() + next((i for i, x in enumerate(m[0]) if x in 'aeo'), 0) for m in re.finditer('[iu]?[aeo][iu]?|[iu]+', v)]
    if len(nuc) < 2: return w
    i = nuc[-2]; return w[:i] + 'áéíóú'['aeiou'.index(w[i])] + w[i+1:]
def plural(w):
    if ' ' in w: a, b = w.split(' ', 1); return plural(a) + ' ' + b
    if w[-1] in 'aeiouáéó': return w + 's'
    if w[-1] == 'z': return w[:-1] + 'ces'
    if w[-1] == 's' and len(re.findall('[aeiouáéíóú]+', w)) > 1 and not re.search('[áéíóú]s$', w): return w
    if w.endswith('ís'): return w + 'es'
    m = re.search('([áéíóú])([ns])$', w); return w[:-2] + 'aeiou'['áéíóú'.index(m[1])] + m[2] + 'es' if m else w + 'es'
def adjective(w):
    if w.endswith('o'): return [w, w[:-1]+'a', w+'s', w[:-1]+'as']
    if w.endswith('or') and w not in ('mejor', 'peor', 'mayor', 'menor'): return [w, w+'a', w+'es', w+'as']
    if re.search('[éá][sn]$', w): b = w[:-2] + 'ea'['éá'.index(w[-2])] + w[-1]; return [w, b+'a', b+'es', b+'as']
    p = plural(w); return [w, w, p, p]
if __name__ == '__main__':
    for v in 'hablar comer vivir tener dormir pedir jugar buscar llegar empezar conocer leer decir poner seguir sentir'.split():
        x = verb(v); print(v, x['pres1s'], x['pres3s'], x['pres1p'], x['pret1s'], x['pret3s'], x['pret3p'], x['fut1s'], x['ger'], x['pp'], x['imp'], x['sub2'], x['impc'])
    print([plural(x) for x in 'casa autobús lápiz canción lunes café inglés mes país'.split()], adjective('inglés'), adjective('rojo'), adjective('feliz'))
