"""Tercer lote de puzzles (2026-12-11): 2.500 de 0 a 800, 2.500 de 1600 a 2400 y 250 más de 800 a 1600.

Es el pedido de Francisco para poder elegir el rango con su Elo (más y menos 400). Usa el mismo
endpoint de filtro del visor de datasets de Hugging Face que el lote 2 (Lichess/chess-puzzles, CC0) y
reparte cada tramo en mate, apertura, medio juego y final en la misma proporción que el lote 2
(65 · 50 · 65 · 70 de cada 250).

Bajo 700 casi no hay puzzles con los filtros de calidad del lote 2, porque los de rating bajo tienen
más desviación: entre 400 y 499 quedan 11 y entre 500 y 599, 74. Ahí se usa un filtro más suave
(popularidad 75, 200 partidas y desviación hasta 110), con el que hay miles por tramo.

Si un tramo no llena el cupo de un grupo (pasa con las aperturas en los ratings más bajos), el resto
se completa con puzzles de los otros grupos. Ninguno se repite con los lotes anteriores y cada uno se
valida con python-chess. Escribe lichess_lote3.json.

    python bajar_lichess_lote3.py
"""
import json, math, random, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import chess

sys.stdout.reconfigure(encoding='utf-8')
AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / 'lichess_lote3.json'
BASE = 'https://datasets-server.huggingface.co/filter'
ESTRICTO = '"Popularity">=85 AND "NbPlays">=1000 AND "RatingDeviation"<=85'
SUAVE = '"Popularity">=75 AND "NbPlays">=200 AND "RatingDeviation"<=110'
PROPORCION = {'mate': 65, 'opening': 50, 'middlegame': 65, 'endgame': 70}
GENERICOS = {'short', 'long', 'oneMove', 'veryLong', 'middlegame', 'endgame', 'opening', 'crushing', 'advantage',
             'master', 'masterVsMaster', 'superGM', 'equality', 'kingsideAttack', 'queensideAttack', 'mate',
             'mateIn1', 'mateIn2', 'mateIn3', 'mateIn4', 'mateIn5'}

# (desde, hasta, cuántos, filtro)
TRAMOS = [(0, 399, 300, SUAVE), (400, 499, 550, SUAVE), (500, 599, 550, SUAVE), (600, 699, 550, SUAVE),
          (700, 799, 550, ESTRICTO)]
TRAMOS += [(a, a + 99 if a < 2300 else 2400, 313 if a < 2000 else 312, ESTRICTO) for a in range(1600, 2400, 100)]
TRAMOS += [(a, a + 99, 32 if a < 1000 else 31, ESTRICTO) for a in range(800, 1600, 100)]


def cupos(n):
    total = sum(PROPORCION.values())
    c = {g: math.floor(n * v / total) for g, v in PROPORCION.items()}
    for g in sorted(PROPORCION, key=lambda g: -PROPORCION[g])[: n - sum(c.values())]:
        c[g] += 1
    return c


def pedir(where, offset, length=100):
    q = urllib.parse.urlencode({'dataset': 'Lichess/chess-puzzles', 'config': 'default', 'split': 'train',
                                'where': where, 'offset': offset, 'length': length})
    for intento in range(6):
        try:
            with urllib.request.urlopen(BASE + '?' + q, timeout=180) as r:
                d = json.load(r)
                return d.get('num_rows_total', 0), [x['row'] for x in d.get('rows', [])]
        except Exception as e:
            print('  reintento', intento + 1, str(e)[:80], flush=True)
            time.sleep(5 + 6 * intento)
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


vistos = set()
for f in AQUI.glob('lichess*.json'):
    if f.name != SALIDA.name:
        vistos |= {p['id'] for p in json.loads(f.read_text(encoding='utf-8'))}
print('ya en el mod:', len(vistos), flush=True)
candado = threading.Lock()


def bajar(tramo):
    a, b, n, filtro = tramo
    rnd = random.Random(f'lote3-{a}')
    cupo = cupos(n)
    tope = {g: max(8, math.ceil(c * 0.35)) for g, c in cupo.items()}
    elegidos = {g: [] for g in cupo}
    temas = {g: {} for g in cupo}
    libre = False   # segunda fase: cualquier grupo llena lo que falte

    def lleno():
        return sum(len(v) for v in elegidos.values()) >= n

    def falta(g):
        return not lleno() and (libre or len(elegidos[g]) < cupo[g])

    def tomar(rows):
        for row in rows:
            th = row['Themes'] or []
            g = grupo(th)
            if not g or not falta(g) or 'equality' in th or not (a <= row['Rating'] <= b):
                continue
            tacticos = [x for x in th if x not in GENERICOS]
            clave = tacticos[0] if tacticos else 'otro'
            if temas[g].get(clave, 0) >= tope[g] * (2 if libre else 1):
                continue
            if not valido(row):
                continue
            with candado:
                if row['PuzzleId'] in vistos:
                    continue
                vistos.add(row['PuzzleId'])
            temas[g][clave] = temas[g].get(clave, 0) + 1
            elegidos[g].append(row)

    rango = f'"Rating">={a} AND "Rating"<={b} AND {filtro}'
    fuentes = {'general': rango, 'apertura': rango + ' AND "OpeningTags" IS NOT NULL'}
    totales, usados, pedidos = {}, {k: set() for k in fuentes}, 0
    limite = 30 + n // 8
    while not lleno() and pedidos < limite:
        if not libre and pedidos >= limite * 2 // 3:
            libre = True
        abiertas = falta('opening') and not libre
        clave = 'apertura' if abiertas and (pedidos % 2 == 1 or not any(falta(g) for g in cupo if g != 'opening')) else 'general'
        total = totales.get(clave)
        if total is None:
            total, rows = pedir(fuentes[clave], 0)
            totales[clave] = total
            usados[clave].add(0)
        else:
            paginas = max(1, math.ceil(total / 100))
            libres = [i for i in range(paginas) if i not in usados[clave]]
            if not libres:
                if clave == 'apertura':
                    libre = True   # no quedan aperturas en este tramo
                    continue
                break
            i = rnd.choice(libres)
            usados[clave].add(i)
            _, rows = pedir(fuentes[clave], i * 100)
        pedidos += 1
        tomar(rows)
        if not total:
            break
    hechos = sum(len(v) for v in elegidos.values())
    print(f'{a}-{b}: {hechos}/{n} (' + ', '.join(f'{g} {len(v)}' for g, v in elegidos.items()) + f'), {pedidos} pedidos', flush=True)
    return [r for g in cupo for r in elegidos[g]]


inicio = time.time()
with ThreadPoolExecutor(max_workers=4) as ex:
    partes = list(ex.map(bajar, TRAMOS))
todos = [r for parte in partes for r in parte]
out = [{'id': r['PuzzleId'], 'fen': r['FEN'], 'moves': r['Moves'].split(), 'rating': r['Rating'], 'themes': r['Themes'] or []}
       for r in todos]
SALIDA.write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
bajo = sum(1 for p in out if p['rating'] < 800)
medio = sum(1 for p in out if 800 <= p['rating'] < 1600)
alto = sum(1 for p in out if p['rating'] >= 1600)
print(f'total {len(out)}: {bajo} bajo 800, {medio} de 800 a 1600, {alto} de 1600 a 2400 ({(time.time() - inicio) / 60:.1f} min)', flush=True)
