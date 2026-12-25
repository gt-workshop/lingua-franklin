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
 'haber': dict(pres=W('he has ha hemos han'), strong='hub', fut='habr', sub2='hayas'),
 'tener': dict(yo='tengo', ch='ie', strong='tuv', fut='tendr', imp='ten'), 'venir': dict(yo='vengo', ch='ie', strong='vin', fut='vendr', imp='ven', ger='viniendo'),
 'valer': dict(yo='valgo', fut='valdr'), 'poner': dict(yo='pongo', strong='pus', fut='pondr', imp='pon', pp='puesto'), 'salir': dict(yo='salgo', fut='saldr', imp='sal'),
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
for k, vs in {'ie': """hervir advertir sugerir negar regar convertir cerrar pensar empezar comenzar despertar sentar perder entender encender preferir sentir recomendar divertir mentir nevar calentar
    acertar alentar apretar arrendar ascender atender atravesar confesar defender desalentar descender desmentir digerir diferir enterrar extender fregar gobernar helar herir herrar inferir invertir manifestar merendar pervertir plegar desplegar quebrar referir reventar segar sembrar sosegar temblar tender tentar transferir tropezar verter arrepentir consentir presentir resentir discernir interferir conferir encomendar enmendar asentar trascender revertir asentir disentir requerir adherir ingerir subvertir""",
    'ue': """morder resolver sonar reprobar dormir encontrar costar mostrar contar recordar almorzar soñar mover doler acostar probar llover volar colgar
    absolver acordar agorar apostar aprobar avergonzar cocer colar comprobar concordar consolar conmover demostrar desaprobar descolgar disolver esforzar forzar moler poblar promover remover renovar reforzar retorcer rodar rogar soldar soltar torcer tostar tronar volcar revolcar desconsolar descontar remorder adormir""",
    'i': 'rendir perseguir elegir pedir servir repetir seguir vestir despedir conseguir medir impedir competir corregir derretir gemir teñir reñir ceñir concebir proseguir desvestir expedir embestir invertirx', 'uu': 'jugar'}.items():
    for v in vs.split(): CH[v] = k
ACC = """ampliar guiar variar fotografiar criar espiar desafiar vaciar enfriar resfriar liar aliar desviar fiar desconfiar rociar enviar reenviar averiar contrariar telegrafiar
    actuar evaluar situar efectuar acentuar insinuar habituar puntuar perpetuar fluctuar devaluar exceptuar graduar continuar atenuar tatuar interactuar valuar""".split()                         # guío, actúo
INNER = dict(reunir='reún', prohibir='prohíb', aislar='aísl', aullar='aúll', maullar='maúll', rehusar='rehús', cohibir='cohíb', arraigar='arraíg')     # reúno, prohíbo
PRE = 'con com contra de des dis en entre ex im inter intro man ob o pos pre pro re retro sobre sos sub super su abs a ante tras trans atra'.split()
def family(inf):
    "Verbs built on an irregular one follow it: mantener like tener, proponer like poner."
    if inf in IRR: return IRR[inf]
    for base in ('tener', 'poner', 'venir', 'hacer', 'decir', 'traer', 'salir', 'ver', 'volver', 'caer', 'poseer', 'leer', 'creer', 'reír'):
        pre = inf[:-len(base)]
        if inf.endswith(base) and pre in PRE + ['satis', 'mal', 'ben', 'dese', 'devol', 'desen', 'desem']:
            d = {}
            for k, x in IRR[base].items(): d[k] = [pre + y for y in x] if isinstance(x, list) else x if k == 'ch' else pre + x
            d['imp'] = {'tener': pre + 'tén', 'poner': pre + 'pón', 'venir': pre + 'vén', 'hacer': pre + 'haz', 'decir': pre + 'dice', 'salir': pre + 'sal'}.get(base, d.get('imp')) or None
            if base == 'ver': d['pres'] = [pre + x for x in W('veo vés vé vemos vén')]; d['pret'] = [pre + x for x in W('ví viste vió vimos vieron')]; d['imp'] = pre + 'vé'
            if inf in ('maldecir', 'bendecir'): d['pp'], d['fut'] = pre + 'decido', inf
            if inf == 'predecir': d['fut'] = inf
            return IRR.setdefault(inf, {k: x for k, x in d.items() if x})
    if inf == 'discernir': return IRR.setdefault(inf, dict(ch='ie', pret=W('discerní discerniste discernió discernimos discernieron'), ger='discerniendo'))
    if inf in ('adquirir', 'inquirir'): b = inf[:-3]; return IRR.setdefault(inf, dict(pres=[b[:-1] + x for x in W('iero ieres iere irimos ieren')], imp=b[:-1] + 'iere', sub2=b[:-1] + 'ieras'))
    if inf in ('roer', 'corroer'): b = inf[:-2]; return IRR.setdefault(inf, dict(pret=[b + x for x in W('í íste yó ímos yeron')], ger=b + 'yendo', pp=b + 'ído'))
    if inf == 'satisfacer': return IRR.setdefault(inf, dict(yo='satisfago', strong='satisfic', fut='satisfar', imp='satisface', pp='satisfecho'))
    if inf.endswith('ducir'): return IRR.setdefault(inf, dict(strong=inf[:-3] + 'j'))
    if inf.endswith('scribir'): return IRR.setdefault(inf, dict(pp=inf[:-3] + 'to'))
    if inf.endswith('cubrir') or inf == 'reabrir': return IRR.setdefault(inf, dict(pp=inf[:-3] + 'ierto'))
    if inf.endswith('solver'): return IRR.setdefault(inf, dict(ch='ue', pp=inf[:-5] + 'uelto'))
    if inf in ('freír', 'desleír'): b = inf[:-3]; return IRR.setdefault(inf, dict(pres=[b + x for x in W('ío íes íe eímos íen')], pret=[b + x for x in W('eí eíste ió eímos ieron')], ger=b + 'iendo', pp='frito' if b == 'fr' else b + 'eído', imp=b + 'íe', sub2=b + 'ías', fut=b + 'eir'))
    if inf in ('poseer', 'proveer'): b = inf[:-2]; return IRR.setdefault(inf, dict(pret=[b + x for x in W('í íste yó ímos yeron')], ger=b + 'yendo', pp='provisto' if b == 'prove' else b + 'ído'))
    if inf in ACC or inf in INNER:
        b = INNER.get(inf) or inf[:-3] + {'i': 'í', 'u': 'ú'}[inf[-3]]; e = 'o as a amos an' if inf.endswith('ar') else 'o es e imos en'; x = 'es' if inf.endswith('ar') else 'as'
        if inf == 'arraigar': return {}
        return IRR.setdefault(inf, dict(pres=[(inf[:-2] if i == 3 else b) + y for i, y in enumerate(W(e))], imp=b + W(e)[2], sub2=b + x))
    return IRR.setdefault(inf, {'yo': 'quepo', 'strong': 'cup', 'fut': 'cabr', 'sub2': 'quepas'}) if inf == 'caber' else {}
def bend(stem, ch):
    a = CHANGE[ch]; i = stem.rfind(a); return stem[:i] + ('üe' if ch == 'ue' and stem[i-1:i] == 'g' else {'uu': 'ue'}.get(ch, ch)) + stem[i+1:]
def hard(stem, inf, e):
    "Keep the sound of the last consonant before an e."
    if inf[-2:] == 'ar' and e[0] in 'eé':
        for a, b in (('gu', 'gü'), ('c', 'qu'), ('g', 'gu'), ('z', 'c')):
            if stem.endswith(a): return stem[:-len(a)] + b
    return stem
def turn(st, inf):
    "Before a and o: corrijamos, sigamos, torzamos."
    if re.search('g[ei]r$', inf): return st[:-1] + 'j'
    if inf.endswith('guir'): return st[:-1]
    return st[:-1] + 'z' if re.search('[nr]c[ei]r$', inf) or inf == 'cocer' else st
def verb(inf):
    if re.search('[^gq]uir$', inf) and inf not in IRR: b = inf[:-3]; IRR[inf] = dict(pres=[b+x for x in W('uyo uyes uye uimos uyen')], pret=[b+x for x in W('uí uiste uyó uimos uyeron')], ger=b+'uyendo', imp=b+'uye', sub2=b+'uyas')
    I = family(inf); ch = I.get('ch') or CH.get(inf); c = inf[-2:].replace('í', 'i'); s = inf[:-2]; E = END[c]; b = bend(s, ch) if ch else s; out = {'inf': inf}
    pres = I.get('pres') or [(b if i != 3 else s) + e for i, e in enumerate(W(E['pres']))]
    if 'pres' not in I:
        yo = b + 'o'
        if re.search('g[ei]r$', inf): yo = b[:-1] + 'jo'
        elif inf.endswith('guir'): yo = b[:-2] + 'go'
        elif re.search('[nr]c[ei]r$', inf) or inf in ('cocer', 'mecer', 'torcer', 'retorcer'): yo = b[:-1] + 'zo'
        elif re.search('[aeiou]c[ei]r$', inf): yo = b[:-1] + 'zco'
        pres[0] = I.get('yo', yo)
    out |= {f'pres{p}': x for p, x in zip(P, pres)}
    if 'pret' in I: pret = I['pret']
    elif 'strong' in I:
        t = I['strong']; pret = [t+'e', t+'iste', t+'o', t+'imos', t+('eron' if t[-1] == 'j' else 'ieron')]
        if t.endswith('hic') or t == 'satisfic': pret[2] = t[:-1] + 'zo'
    else:
        w = s
        if c == 'ir' and ch: i = s.rfind(CHANGE[ch]); w = s[:i] + {'e': 'i', 'o': 'u'}[CHANGE[ch]] + s[i+1:]
        pret = [(w if i in (2, 4) else hard(s, inf, e)) + e for i, e in enumerate(W(E['pret']))]
    out |= {f'pret{p}': x for p, x in zip(P, pret)} | {f'impf{p}': x for p, x in zip(P, I.get('impf') or [s + e for e in W(E['impf'])])}
    f = I.get('fut', inf); out |= {f'fut{p}': f + e for p, e in zip(P, FUT)} | {f'cond{p}': f + e for p, e in zip(P, COND)}
    g = s
    if c == 'ir' and ch and 'ger' not in I: i = s.rfind(CHANGE[ch]); g = s[:i] + {'e': 'i', 'o': 'u'}[CHANGE[ch]] + s[i+1:]
    if re.search('(ll|ñ)[ei]r$', inf):
        I = {**I, 'ger': g + 'endo'}; out |= {k: re.sub('(ll|ñ)i([óe])', r'\1\2', out[k]) for k in ('pret3s', 'pret3p')}
    out['ger'], out['pp'] = I.get('ger', g + E['ger']), I.get('pp', s + E['pp'])
    out |= {'ppfs': out['pp'][:-1] + 'a', 'ppmp': out['pp'] + 's', 'ppfp': out['pp'][:-1] + 'as'}; out['imp'] = I.get('imp', pres[2]); yo = pres[0][:-1] if 'yo' in I or c != 'ar' else b
    out['sub2'] = I.get('sub2', hard(yo, inf, 'e') + W(E['sub'])[1]); out['impc'] = stress(out['imp']); z = out['sub2'][:-1]
    plain = lambda w: ''.join(dict(zip('áéíóú', 'aeiou')).get(x, x) for x in w); we = turn(hard(g if ch and c == 'ir' and ('ger' not in I or 'ñ' in g) else s, inf, 'e'), inf) + W(E['sub'])[3] if ch and 'yo' not in I and 'sub2' not in I else plain(z) + 'mos'
    out |= {'subj1s': z, 'subj2s': z + 's', 'subj3s': z, 'subj1p': {'oler': 'olamos', 'adquirir': 'adquiramos'}.get(inf, we), 'subj3p': z + 'n'}
    i = out['pret3p'][:-3]; out |= {f'isub{p}': (i[:-1] + 'áéíóú'['aeiou'.index(plain(i[-1]))] if p == '1p' else i) + e for p, e in zip(P, W('ra ras ra ramos ran'))}; return out
def stress(w):
    "An imperative that takes a pronoun keeps its stress: ayuda, ayúdame."
    if re.search('[áéíóú]', w): return w
    v = re.sub('qu|gu(?=[eiéí])', '··', w); nuc = [m.start() + next((i for i, x in enumerate(m[0]) if x in 'aeo'), 0) for m in re.finditer('[iu]?[aeo][iu]?|[iu]+', v)]
    if len(nuc) < 2: return w
    i = nuc[-2]; return w[:i] + 'áéíóú'['aeiou'.index(w[i])] + w[i+1:]
SMALL = 'de del para con sin a al en y por contra'.split()
STRESS = dict(gay='gais', sexy='sexis', spray='espráis', hacker='hackers', resort='resorts', flash='flashes', crush='crushes', bra='brasieres', gamer='gamers', chef='chefs', show='shows', robot='robots', chat='chats', bot='bots', jet='jets', blog='blogs', clip='clips', fan='fans', kit='kits', test='tests', set='sets', ranking='rankings', marketing='marketing', spam='spam', sprint='sprints', catering='caterings', podcast='podcasts', carácter='caracteres', régimen='regímenes', espécimen='especímenes', clóset='clósets', club='clubes', álbum='álbumes', sándwich='sándwiches', suéter='suéteres', líder='líderes', póster='pósters', email='emails', gol='goles', ítem='ítems', récord='récords', estándar='estándares')
def plural(w):
    if ' ' in w:                                                                    # cuentas bancarias, but paradas de autobús
        x = w.split(' '); i = next((i for i, y in enumerate(x) if y in SMALL), len(x)); return ' '.join([plural(y) for y in x[:i]] + x[i:])
    if w in STRESS: return STRESS[w]
    if w[-1] in 'aeiouáéó': return w + 's'
    if w[-1] == 'z': return w[:-1] + 'ces'
    if w[-1] in 'sx' and (len(re.findall('[aeiouáéíóú]+', w)) > 1 or w[-1] == 'x') and not re.search('[áéíóú]s$', w): return w
    if w.endswith('ís') or w[-1] in 'íú': return w + 'es'
    m = re.search('([áéíóú])([ns])$', w)
    if m: return w[:-2] + 'aeiou'['áéíóú'.index(m[1])] + m[2] + 'es'
    if w.endswith('en') and not re.search('[áéíóú]', w):                             # examen, exámenes
        v = [m.start() for m in re.finditer('[aeiou](?![aeiou]*$)', w[:-2])]
        if v: return w[:v[-1]] + 'áéíóú'['aeiou'.index(w[v[-1]])] + w[v[-1]+1:] + 'es'
    return w + ('es' if w[-1] in 'lnrdjyz' or (w[-1] == 's') else 's')
def adjective(w):
    if ' ' in w: h, _, t = w.partition(' '); return [x + ' ' + t for x in adjective(h)]
    if w.endswith('o'): return [w, w[:-1]+'a', w+'s', w[:-1]+'as']
    if w == 'español' or w == 'andaluz': return [w, w + 'a', plural(w), w + 'as']
    if w.endswith('or') and not w.endswith('erior') and w not in ('mejor', 'peor', 'mayor', 'menor'): return [w, w+'a', w+'es', w+'as']
    if re.search('([éá][sn]|ón|ín)$', w) and w not in ('marrón', 'afín', 'ruin', 'cortés', 'descortés'): b = w[:-2] + 'eaoi'['éáóí'.index(w[-2])] + w[-1]; return [w, b+'a', b+'es', b+'as']
    p = plural(w); return [w, w, p, p]
if __name__ == '__main__':
    for v in 'hablar comer vivir tener dormir pedir jugar buscar llegar empezar conocer leer decir poner seguir sentir'.split():
        x = verb(v); print(v, x['pres1s'], x['pres3s'], x['pres1p'], x['pret1s'], x['pret3s'], x['pret3p'], x['fut1s'], x['ger'], x['pp'], x['imp'], x['sub2'], x['impc'])
    print([plural(x) for x in 'casa autobús lápiz canción lunes café inglés mes país'.split()], adjective('inglés'), adjective('rojo'), adjective('feliz'))
