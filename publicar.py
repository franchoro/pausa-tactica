"""Sube los cambios del mod a GitHub (franchoro/pausa-tactica).

    python publicar.py --ver             muestra qué se subiría, sin subir nada
    python publicar.py "qué cambió"      guarda los cambios con ese mensaje y los sube

Si la carpeta no tiene .git (el respaldo del arnés a Drive no lo lleva, así que pasa en el otro computador
después de un pull), primero la conecta al repositorio sin tocar los archivos: los cambios locales quedan
como cambios por subir. Necesita git y haber iniciado sesión con `gh auth login`.
"""
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = 'https://github.com/franchoro/pausa-tactica.git'
AUTOR = ('franchoro', '103784840+franchoro@users.noreply.github.com')  # correo privado de GitHub


def git(*args, check=True):
    r = subprocess.run(['git', *args], cwd=AQUI, capture_output=True, text=True, encoding='utf-8')
    if check and r.returncode:
        sys.exit(f'git {" ".join(args)} falló:\n{r.stderr.strip()}')
    return r.stdout.strip()


def conectar():
    print('Esta carpeta no tiene .git: la conecto al repositorio sin tocar los archivos.')
    git('init', '-b', 'main')
    git('remote', 'add', 'origin', REPO)
    git('fetch', 'origin', 'main')
    git('reset', '--mixed', 'origin/main')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if not (AQUI / '.git').exists():
        conectar()
    git('config', 'user.name', AUTOR[0])
    git('config', 'user.email', AUTOR[1])
    git('add', '-A')
    cambios = git('status', '--short')
    if not cambios:
        print('No hay cambios que subir.')
        return 0
    print(cambios)
    if len(sys.argv) < 2 or sys.argv[1] == '--ver':
        print('\n(--ver: no se subió nada)')
        return 0
    git('commit', '-m', sys.argv[1])
    git('push', 'origin', 'main')
    print('\nSubido: https://github.com/franchoro/pausa-tactica')
    return 0


if __name__ == '__main__':
    sys.exit(main())
