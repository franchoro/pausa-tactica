"""Valida los textos de tecleo contra ENCARGO.md.

Uso:
  python validar.py es_base.json            (archivo base: palabras, pasajes A-D, dificiles, patrones)
  python validar.py es_avanzado.json        (archivo avanzado: 232 pasajes E)
  python validar.py --lexico partes/es_base_lexico.json   (palabras, dificiles y patrones, sin pasajes)
  python validar.py --parte partes/es_avanzado_02.json --idioma es --nivel E --desde 41
      (una parte: lista de pasajes; --desde es el número del primer pasaje, para los largos de E)
Sale con 0 si todo pasa, 1 si hay fallas (las imprime todas).
"""
import json
import sys
from pathlib import Path

MIN = set('abcdefghijklmnopqrstuvwxyz ,.')
MAY = set('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
ES_B = set('áéíóúüñÁÉÍÓÚÑ¿')
DIG = set('0123456789')
SIM_D = set('$&#*@()!%')
SIM_E = set('\'"-/=+_[]<>')


def juego(idioma, nivel):
    s = set(MIN)
    if nivel >= 'B':
        s |= MAY | set('?:;') | (ES_B if idioma == 'es' else set())
    if nivel >= 'C':
        s |= DIG
    if nivel >= 'D':
        s |= SIM_D | ({'¡'} if idioma == 'es' else set())
    if nivel >= 'E':
        s |= SIM_E
    return s


LARGO = {'A': (100, 180), 'B': (150, 250), 'C': (180, 280), 'D': (220, 320)}


def largo_e(n):  # n desde 1
    if n <= 80:
        return 250, 350
    if n <= 170:
        return 300, 450
    return 400, 550


def revisar_texto(t, idioma, nivel, lo, hi, donde, fallas):
    if not isinstance(t, str) or not t:
        fallas.append(f'{donde}: texto vacío o no es texto')
        return
    malos = sorted(set(t) - juego(idioma, nivel))
    if malos:
        fallas.append(f'{donde}: caracteres fuera del nivel {nivel}: {"".join(malos)!r}')
    if not lo <= len(t) <= hi:
        fallas.append(f'{donde}: largo {len(t)} fuera de {lo}-{hi}')
    if '  ' in t or t != t.strip():
        fallas.append(f'{donde}: espacios dobles o en los bordes')
    if nivel == 'A' and not t.endswith('.'):
        fallas.append(f'{donde}: el nivel A termina en punto')


def revisar_titulo(ti, donde, fallas):
    if not isinstance(ti, str) or not ti.strip():
        fallas.append(f'{donde}: sin título')
        return
    if len(ti) > 28:
        fallas.append(f'{donde}: título de {len(ti)} caracteres (máx. 28): {ti!r}')
    if set(ti) & set('"“”‘’\t\n'):
        fallas.append(f'{donde}: título con comillas o saltos: {ti!r}')


def revisar_pasajes(lista, idioma, nivel, desde, donde, fallas, titulos, textos):
    if not isinstance(lista, list):
        fallas.append(f'{donde}: no es una lista')
        return
    for i, p in enumerate(lista):
        n = desde + i
        d = f'{donde} #{n}'
        if not isinstance(p, dict) or set(p) != {'titulo', 'texto'}:
            fallas.append(f'{d}: cada pasaje es {{"titulo", "texto"}}')
            continue
        revisar_titulo(p['titulo'], d, fallas)
        lo, hi = largo_e(n) if nivel == 'E' else LARGO[nivel]
        revisar_texto(p['texto'], idioma, nivel, lo, hi, d, fallas)
        tl = p['titulo'].strip().lower()
        if tl in titulos:
            fallas.append(f'{d}: título repetido ({titulos[tl]}): {p["titulo"]!r}')
        titulos.setdefault(tl, d)
        if p['texto'] in textos:
            fallas.append(f'{d}: texto repetido ({textos[p["texto"]]})')
        textos.setdefault(p['texto'], d)


def revisar_base(d, fallas, con_pasajes=True):
    idioma = d.get('idioma')
    if idioma not in ('es', 'en'):
        fallas.append('idioma tiene que ser "es" o "en"')
        return
    letras = set('abcdefghijklmnopqrstuvwxyz') | (set('áéíóúüñ') if idioma == 'es' else set())
    pal = d.get('palabras', [])
    if len(pal) != 1500:
        fallas.append(f'palabras: {len(pal)} (deben ser 1500)')
    if len(set(pal)) != len(pal):
        fallas.append(f'palabras: {len(pal) - len(set(pal))} repetidas')
    raras = [w for w in pal if not w or set(w) - letras]
    if raras:
        fallas.append(f'palabras con caracteres no permitidos: {raras[:10]}')
    cortas = sum(1 for w in pal if len(w) <= 5)
    guia = sum(1 for w in pal if set(w) <= set('asdfghjkl'))
    arriba = sum(1 for w in pal if set(w) <= set('asdfghjklertyuiopqw'))
    if cortas < 400:
        fallas.append(f'palabras de 5 letras o menos: {cortas} (mín. 400)')
    if guia < 40:
        fallas.append(f'palabras solo de la fila guía (asdfghjkl): {guia} (mín. 40)')
    if arriba < 150:
        fallas.append(f'palabras solo de fila guía + superior: {arriba} (mín. 150)')
    titulos, textos = {}, {}
    pas = d.get('pasajes', {})
    for niv in ('ABCD' if con_pasajes else ''):
        lista = pas.get(niv, [])
        if len(lista) != 25:
            fallas.append(f'pasajes.{niv}: {len(lista)} (deben ser 25)')
        revisar_pasajes(lista, idioma, niv, 1, f'pasajes.{niv}', fallas, titulos, textos)
    dif = d.get('dificiles', {})
    for g, niv in (('1', 'A'), ('2', 'B'), ('3', 'E')):
        lista = dif.get(g, [])
        if len(lista) != 10:
            fallas.append(f'dificiles.{g}: {len(lista)} (deben ser 10)')
        for i, it in enumerate(lista):
            dd = f'dificiles.{g} #{i + 1}'
            if not isinstance(it, dict) or set(it) != {'titulo', 'texto'}:
                fallas.append(f'{dd}: cada item es {{"titulo", "texto"}}')
                continue
            revisar_titulo(it['titulo'], dd, fallas)
            # largo de 120 a 220 y juego del nivel; el punto final no se exige
            revisar_texto(it['texto'], idioma, niv, 120, 220, dd, fallas if niv != 'A' else [])
            if niv == 'A':
                f2 = []
                revisar_texto(it['texto'], idioma, 'A', 120, 220, dd, f2)
                fallas.extend(x for x in f2 if 'termina en punto' not in x)
            tl = it['titulo'].strip().lower()
            if tl in titulos:
                fallas.append(f'{dd}: título repetido ({titulos[tl]})')
            titulos.setdefault(tl, dd)
    pat = d.get('patrones', {})
    vistos = set()
    for g in '123':
        lista = pat.get(g, [])
        if len(lista) != 10:
            fallas.append(f'patrones.{g}: {len(lista)} (deben ser 10)')
        for p in lista:
            if not isinstance(p, str) or not 2 <= len(p) <= 4:
                fallas.append(f'patrones.{g}: {p!r} tiene que tener de 2 a 4 letras')
                continue
            if g == '1' and set(p) - set('abcdefghijklmnopqrstuvwxyz'):
                fallas.append(f'patrones.1: {p!r} solo a-z sin tilde')
            if set(p) - letras:
                fallas.append(f'patrones.{g}: {p!r} con caracteres no permitidos')
            if p in vistos:
                fallas.append(f'patrones.{g}: {p!r} repetido')
            vistos.add(p)
            n = sum(1 for w in pal if p in w)
            if n < 8:
                fallas.append(f'patrones.{g}: {p!r} aparece en {n} palabras (mín. 8)')
    return {'palabras': len(pal), 'cortas': cortas, 'guia': guia, 'guia+superior': arriba,
            'pasajes': {k: len(v) for k, v in pas.items()},
            'dificiles': {k: len(v) for k, v in dif.items()}, 'patrones': {k: len(v) for k, v in pat.items()}}


def main():
    a = sys.argv[1:]
    fallas = []
    if a and a[0] == '--lexico':
        d = json.loads(Path(a[1]).read_text(encoding='utf-8'))
        resumen = revisar_base(d, fallas, con_pasajes=False)
    elif a and a[0] == '--parte':
        ruta = Path(a[1])
        op = dict(zip(a[2::2], a[3::2]))
        idioma, nivel, desde = op.get('--idioma', 'es'), op.get('--nivel', 'E'), int(op.get('--desde', '1'))
        lista = json.loads(ruta.read_text(encoding='utf-8'))
        if isinstance(lista, dict):
            lista = lista.get('pasajes', {}).get(nivel, lista)
        revisar_pasajes(lista, idioma, nivel, desde, ruta.name, fallas, {}, {})
        resumen = {'pasajes': len(lista), 'desde': desde, 'hasta': desde + len(lista) - 1}
    else:
        ruta = Path(a[0])
        raw = ruta.read_bytes()
        if raw.startswith(b'\xef\xbb\xbf'):
            fallas.append('el archivo tiene BOM')
        d = json.loads(raw.decode('utf-8-sig'))
        if 'palabras' in d:
            resumen = revisar_base(d, fallas)
        else:
            idioma = d.get('idioma')
            lista = d.get('pasajes', {}).get('E', [])
            if len(lista) != 232:
                fallas.append(f'pasajes.E: {len(lista)} (deben ser 232)')
            revisar_pasajes(lista, idioma, 'E', 1, 'pasajes.E', fallas, {}, {})
            resumen = {'pasajes.E': len(lista)}
    print(json.dumps(resumen, ensure_ascii=False))
    if fallas:
        print(f'{len(fallas)} falla(s):')
        for f in fallas:
            print(' -', f)
        return 1
    print('validación OK')
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
