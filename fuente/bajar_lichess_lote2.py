"""Segundo lote de puzzles (2026-12-10): 2.000 más, de 800 a 1600, repartidos por fase.

Francisco ya había hecho cada uno de los 250 del primer lote unas tres veces. Este lote usa el
endpoint de filtro del visor de datasets de Hugging Face (Lichess/chess-puzzles, CC0), que deja
pedir por rating directo, y reparte cada tramo de 100 puntos en cuatro grupos:

    mate (cualquier fase) 65 · apertura 50 · medio juego 65 · final 70  = 250 por tramo

Los de apertura se buscan entre los puzzles con OpeningTags (los que nacen antes de la jugada 20),
porque en la tabla completa son pocos. Mismos filtros de calidad que el primer lote, ninguno
repetido con lichess.json, y cada uno validado con python-chess. Escribe lichess_lote2.json.

    python bajar_lichess_lote2.py
"""
import json, random, sys, time, urllib.parse, urllib.request
from pathlib import Path
import chess

sys.stdout.reconfigure(encoding='utf-8')
random.seed(20261210)
AQUI = Path(__file__).resolve().parent
BASE = 'https://datasets-server.huggingface.co/filter'
CALIDAD = '"Popularity">=85 AND "NbPlays">=1000 AND "RatingDeviation"<=85'
TRAMOS = [(a, a + 99) for a in range(800, 1600, 100)]
TRAMOS[-1] = (1500, 1600)
CUPOS = {'mate': 65, 'opening': 50, 'middlegame': 65, 'endgame': 70}
TOPE_TEMA = 22          # cuántos puzzles de un mismo tema táctico por tramo y grupo, como máximo
GENERICOS = {'short', 'long', 'oneMove', 'veryLong', 'middlegame', 'endgame', 'opening', 'crushing', 'advantage',
             'master', 'masterVsMaster', 'superGM', 'equality', 'kingsideAttack', 'queensideAttack', 'mate',
             'mateIn1', 'mateIn2', 'mateIn3', 'mateIn4', 'mateIn5'}


def pedir(where, offset, length=100):
    q = urllib.parse.urlencode({'dataset': 'Lichess/chess-puzzles', 'config': 'default', 'split': 'train',
                                'where': where, 'offset': offset, 'length': length})
    for intento in range(5):
        try:
            with urllib.request.urlopen(BASE + '?' + q, timeout=90) as r:
                d = json.load(r)
                return d.get('num_rows_total', 0), [x['row'] for x in d.get('rows', [])]
        except Exception as e:
            print('  reintento', intento + 1, e, flush=True)
            time.sleep(4 + 4 * intento)
    return 0, []


def valido(row):
    b = chess.Board(row['FEN'])
    if not b.is_valid():
        return False
    moves = row['Moves'].split()
    if len(moves) < 2 or len(moves) > 8:
        return False
    for u in moves:
        m = chess.Move.from_uci(u)
        if m not in b.legal_moves:
            return False
        b.push(m)
    themes = row['Themes'] or []
    if any(t.startswith('mate') for t in themes) and not b.is_checkmate():
        return False
    return True


def grupo(themes):
    if 'mate' in themes or any(t.startswith('mateIn') for t in themes):
        return 'mate'
    for g in ('opening', 'middlegame', 'endgame'):
        if g in themes:
            return g
    return None


previos = set()
for f in AQUI.glob('lichess*.json'):
    if f.name != 'lichess_lote2.json':
        previos |= {p['id'] for p in json.loads(f.read_text(encoding='utf-8'))}
print('ya en el mod:', len(previos), flush=True)

elegidos = {t: {g: [] for g in CUPOS} for t in TRAMOS}
temas = {t: {g: {} for g in CUPOS} for t in TRAMOS}
vistos = set(previos)
totales = {}
pedidos = 0


def falta(t, g):
    return len(elegidos[t][g]) < CUPOS[g]


def tomar(t, rows):
    for row in rows:
        if row['PuzzleId'] in vistos:
            continue
        th = row['Themes'] or []
        g = grupo(th)
        if not g or not falta(t, g) or 'equality' in th:
            continue
        if not (t[0] <= row['Rating'] <= t[1]):
            continue
        tacticos = [x for x in th if x not in GENERICOS]
        clave = tacticos[0] if tacticos else 'otro'
        if temas[t][g].get(clave, 0) >= TOPE_TEMA:
            continue
        if not valido(row):
            continue
        temas[t][g][clave] = temas[t][g].get(clave, 0) + 1
        vistos.add(row['PuzzleId'])
        elegidos[t][g].append(row)


for t in TRAMOS:
    rango = f'"Rating">={t[0]} AND "Rating"<={t[1]} AND {CALIDAD}'
    fuentes = {'general': rango, 'apertura': rango + ' AND "OpeningTags" IS NOT NULL'}
    intentos = 0
    while any(falta(t, g) for g in CUPOS) and intentos < 60:
        intentos += 1
        clave = 'apertura' if falta(t, 'opening') and (intentos % 2 == 0 or not any(falta(t, g) for g in CUPOS if g != 'opening')) else 'general'
        where = fuentes[clave]
        total = totales.get((t, clave))
        if total is None:
            total, rows = pedir(where, 0, 1)
            totales[(t, clave)] = total
        offset = random.randrange(0, max(1, total - 100))
        _, rows = pedir(where, offset)
        pedidos += 1
        tomar(t, rows)
        time.sleep(0.3)
    print(f'{t[0]}-{t[1]}: ' + ', '.join(f'{g} {len(v)}/{CUPOS[g]}' for g, v in elegidos[t].items()) + f'  ({intentos} pedidos)', flush=True)

todos = [r for t in TRAMOS for g in CUPOS for r in elegidos[t][g]]
out = [{'id': r['PuzzleId'], 'fen': r['FEN'], 'moves': r['Moves'].split(), 'rating': r['Rating'], 'themes': r['Themes'] or []} for r in todos]
(AQUI / 'lichess_lote2.json').write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
print('total', len(out), 'pedidos', pedidos, flush=True)
