"""Une las partes del español en los dos archivos que lee armar.py y los valida.

  partes/es_base_lexico.json + partes/es_base_{A,B,C,D}.json  ->  es_base.json
  partes/es_avanzado_01..07.json                               ->  es_avanzado.json

Uso: python unir.py   (desde fuente/tecleo). No escribe un archivo si le falta alguna parte.
"""
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
P = AQUI / 'partes'


def leer(nombre):
    f = P / nombre
    return json.loads(f.read_text(encoding='utf-8-sig')) if f.exists() else None


def escribir(nombre, datos):
    (AQUI / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding='utf-8')
    r = subprocess.run([sys.executable, str(AQUI / 'validar.py'), str(AQUI / nombre)],
                       capture_output=True, text=True, encoding='utf-8')
    print(f'== {nombre}\n{r.stdout.strip()}')
    return r.returncode


sys.stdout.reconfigure(encoding='utf-8')
codigo = 0
lex = leer('es_base_lexico.json')
niveles = {n: leer(f'es_base_{n}.json') for n in 'ABCD'}
faltan = [k for k, v in {'lexico': lex, **niveles}.items() if v is None]
if faltan:
    print('es_base: faltan partes', faltan)
    codigo = 1
else:
    codigo |= escribir('es_base.json', {'idioma': 'es', 'palabras': lex['palabras'], 'pasajes': niveles,
                                        'dificiles': lex['dificiles'], 'patrones': lex['patrones']})

E, faltan = [], []
for i in range(1, 8):
    parte = leer(f'es_avanzado_{i:02d}.json')
    if parte is None:
        faltan.append(i)
    else:
        E.extend(parte if isinstance(parte, list) else parte['pasajes']['E'])
if faltan:
    print('es_avanzado: faltan partes', faltan)
    codigo = 1
else:
    codigo |= escribir('es_avanzado.json', {'idioma': 'es', 'pasajes': {'E': E}})
sys.exit(codigo)
