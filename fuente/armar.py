"""Arma la página de Pausa Táctica desde plantilla.html, los puzzles y los textos de tecleo.

    python armar.py

Lee:
- lichess*.json: los puzzles (lichess.json, los 250 del primer lote; lichess_lote2.json, los 2.000
  del 2026-12-10; lichess_lote3.json, los 5.250 de 0 a 2400 del 2026-12-11). Se juntan sin repetir.
- tecleo/<idioma>_base.json y tecleo/<idioma>_avanzado.json (es y en): palabras, pasajes, palabras
  difíciles y patrones de las lecciones de tecleo. Si falta alguno, la página igual funciona y esas
  lecciones se reemplazan por práctica de palabras.

Escribe dos archivos:
- ../web/pausa-tactica.html: la que abre la ventana del mod (documento completo, con charset).
- artefacto.html: la misma página sin el esqueleto, para publicarla en el artefacto de claude.ai
  (https://claude.ai/artifact/YY5sBuJVHAxKJDzzJrsmCi), que agrega su propio <head>.
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
GENERICOS = {'short', 'long', 'oneMove', 'veryLong', 'middlegame', 'endgame', 'opening', 'crushing', 'advantage',
             'master', 'masterVsMaster', 'superGM', 'kingsideAttack', 'queensideAttack'}


def leer(p):
    return json.loads(p.read_text(encoding='utf-8'))


vistos, raw = set(), []
for f in sorted(AQUI.glob('lichess*.json')):
    for p in leer(f):
        if p['id'] in vistos:
            continue
        vistos.add(p['id'])
        raw.append([p['id'], p['fen'], ' '.join(p['moves']), p['rating'], ' '.join(t for t in p['themes'] if t not in GENERICOS)])

tecleo, avisos = {}, []
for idioma in ('es', 'en'):
    d = {'palabras': [], 'pasajes': {}, 'dificiles': {}, 'patrones': {}}
    for parte in ('base', 'avanzado'):
        f = AQUI / 'tecleo' / f'{idioma}_{parte}.json'
        if not f.exists():
            avisos.append(f'falta {f.name}')
            continue
        j = leer(f)
        d['palabras'] += j.get('palabras', [])
        d['pasajes'].update(j.get('pasajes', {}))
        d['dificiles'].update(j.get('dificiles', {}))
        d['patrones'].update(j.get('patrones', {}))
    tecleo[idioma] = d

cuerpo = (AQUI / 'plantilla.html').read_text(encoding='utf-8')
cuerpo = cuerpo.replace('/*PUZZLES*/[]', json.dumps(raw, ensure_ascii=False, separators=(',', ':')))
cuerpo = cuerpo.replace('/*TECLEO*/{}', json.dumps(tecleo, ensure_ascii=False, separators=(',', ':')))
(AQUI / 'artefacto.html').write_text(cuerpo, encoding='utf-8', newline='\n')
completo = ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n' + cuerpo + '\n</html>\n')
(AQUI.parent / 'web' / 'pausa-tactica.html').write_text(completo, encoding='utf-8', newline='\n')
pasajes = {k: sum(len(v) for v in d['pasajes'].values()) for k, d in tecleo.items()}
print(f'{len(raw)} puzzles; pasajes de tecleo {pasajes}; web/pausa-tactica.html y fuente/artefacto.html al día')
for a in avisos:
    print('ojo:', a)
