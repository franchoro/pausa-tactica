"""Baja puzzles de la base abierta de Lichess (CC0) desde el visor de datasets de Hugging Face.

Lee bloques de 100 filas desde posiciones al azar de la tabla (6,1 millones de puzzles) y se queda
con los de rating 800 a 1200 bien valorados y muy jugados, 50 por tramo de 100 puntos, sin que un
tema se coma el tramo. Valida cada uno con python-chess y escribe lichess.json.
"""
import json, random, sys, time, urllib.parse, urllib.request
import chess

sys.stdout.reconfigure(encoding='utf-8')
random.seed(20261105)
BASE = 'https://datasets-server.huggingface.co/rows'
TOTAL = 6157341
POR_TRAMO = 50
TRAMOS = [(800, 899), (900, 999), (1000, 1099), (1100, 1200)]
GENERICOS = {'short', 'long', 'oneMove', 'veryLong', 'middlegame', 'endgame', 'opening', 'crushing', 'advantage',
             'master', 'masterVsMaster', 'superGM', 'equality', 'kingsideAttack', 'queensideAttack'}


def pedir(offset):
    q = urllib.parse.urlencode({'dataset': 'Lichess/chess-puzzles', 'config': 'default', 'split': 'train', 'offset': offset, 'length': 100})
    for intento in range(4):
        try:
            with urllib.request.urlopen(BASE + '?' + q, timeout=60) as r:
                return [x['row'] for x in json.load(r).get('rows', [])]
        except Exception as e:
            print('  reintento', intento + 1, e)
            time.sleep(3 + 3 * intento)
    return []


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


elegidos = {t: [] for t in TRAMOS}
temas = {t: {} for t in TRAMOS}
vistos = set()
pedidos = 0
while any(len(v) < POR_TRAMO for v in elegidos.values()) and pedidos < 160:
    rows = pedir(random.randrange(0, TOTAL - 100))
    pedidos += 1
    for row in rows:
        r = row['Rating']
        tramo = next((t for t in TRAMOS if t[0] <= r <= t[1]), None)
        if not tramo or len(elegidos[tramo]) >= POR_TRAMO or row['PuzzleId'] in vistos:
            continue
        if row['Popularity'] < 85 or row['NbPlays'] < 1000 or row['RatingDeviation'] > 85:
            continue
        if 'equality' in (row['Themes'] or []) or not valido(row):
            continue
        th = [t for t in (row['Themes'] or []) if t not in GENERICOS]
        clave = th[0] if th else 'otro'
        if temas[tramo].get(clave, 0) >= 10:
            continue
        temas[tramo][clave] = temas[tramo].get(clave, 0) + 1
        vistos.add(row['PuzzleId'])
        elegidos[tramo].append(row)
    if pedidos % 10 == 0:
        print(f'{pedidos} pedidos: ' + ', '.join(f'{t[0]}-{t[1]} {len(v)}' for t, v in elegidos.items()))
    time.sleep(0.4)

todos = [r for v in elegidos.values() for r in v]
for t in TRAMOS:
    print(f'{t[0]}-{t[1]}: {len(elegidos[t])}; ' + ', '.join(f'{k} {n}' for k, n in sorted(temas[t].items(), key=lambda x: -x[1])[:8]))
out = [{'id': r['PuzzleId'], 'fen': r['FEN'], 'moves': r['Moves'].split(), 'rating': r['Rating'], 'themes': r['Themes'] or []} for r in todos]
json.dump(out, open('lichess.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('total', len(out), 'pedidos', pedidos)
