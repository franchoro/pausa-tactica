"""Ventana flotante de Pausa Táctica para el mod pausa-tactica (TARS para Francisco, 2026-11-05).

Un mod de Claude no puede dibujar una ventana flotante dentro de la app, así que esta es una ventana
real de Windows: Edge en modo aplicación (sin barras), con un perfil propio, siempre encima de las
demás y que se puede mover a cualquier parte.

    python ventana.py abrir <sesión>     la muestra (la crea centrada la primera vez) y anota la sesión
    python ventana.py ocultar <sesión>   borra la sesión; si ya no queda ninguna pensando, la oculta
    python ventana.py cerrar             la cierra de verdad (WM_CLOSE)
    python ventana.py estado             dice si existe y si está visible

Ocultar en vez de cerrar deja el puzzle donde iba y la vuelve a mostrar al instante. Varias sesiones de
Claude pueden pensar a la vez: la ventana se oculta solo cuando terminan todas (activos.json).
Solo usa la biblioteca estándar (ctypes), así que sirve igual con el Python de Anaconda del notebook.
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

TITULO = 'Pausa Táctica'
AQUI = Path(__file__).resolve().parent
PAGINA = (AQUI.parent / 'web' / 'pausa-tactica.html').resolve()
ESTADO = Path.home() / '.claude' / 'mods-state' / 'pausa-tactica'
PERFIL = ESTADO / 'perfil-edge'
ACTIVOS = ESTADO / 'activos.json'
POSICION = ESTADO / 'posicion.json'
ANCHO, ALTO = 470, 600          # en píxeles lógicos (al 100 %); se escalan con el DPI de la pantalla
BARRA_LATERAL = 215             # ancho lógico de la barra de sesiones de Claude, para centrar en el chat
VENCE_S = 45 * 60               # una sesión que no avisó su fin en 45 min se da por terminada

user32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass

EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
# Sin argtypes, ctypes pasa -1 como entero de 32 bits y en 64 bits no llega como HWND_TOPMOST.
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
user32.SetWindowPos.restype = wt.BOOL
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.GetForegroundWindow.restype = ctypes.c_void_p
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.IsIconic.argtypes = [wt.HWND]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.BringWindowToTop.argtypes = [wt.HWND]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.c_void_p]
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.AttachThreadInput.argtypes = [wt.DWORD, wt.DWORD, wt.BOOL]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
try:
    user32.GetDpiForWindow.argtypes = [wt.HWND]
    user32.GetDpiForWindow.restype = wt.UINT
except AttributeError:
    pass
HWND_TOPMOST = wt.HWND(-1)
SWP_NOSIZE, SWP_NOMOVE, SWP_SHOWWINDOW, SWP_NOACTIVATE = 0x1, 0x2, 0x40, 0x10
SW_HIDE, SW_SHOWNOACTIVATE, SW_RESTORE = 0, 4, 9
WM_CLOSE = 0x10


def ventanas():
    """Las ventanas de primer nivel cuyo título es el de la página (visibles u ocultas)."""
    halladas = []

    def cada(hwnd, _):
        largo = user32.GetWindowTextLengthW(hwnd)
        if largo:
            buf = ctypes.create_unicode_buffer(largo + 1)
            user32.GetWindowTextW(hwnd, buf, largo + 1)
            if buf.value == TITULO or buf.value.startswith(TITULO + ' '):
                clase = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, clase, 64)
                if clase.value.startswith('Chrome_WidgetWin'):
                    halladas.append(hwnd)
        return True

    user32.EnumWindows(EnumWindowsProc(cada), 0)
    return halladas


def edge():
    for base in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles'), os.environ.get('LOCALAPPDATA')):
        if base:
            p = Path(base) / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
            if p.exists():
                return str(p)
    return 'msedge'


def area_de_trabajo():
    r = wt.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
    return r


def escala():
    try:
        return user32.GetDpiForSystem() / 96
    except Exception:
        return 1.0


def rect(hwnd):
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r


def dpi_de(hwnd):
    try:
        return user32.GetDpiForWindow(hwnd) / 96 or escala()
    except Exception:
        return escala()


def ventana_claude():
    """La ventana principal de la app de Claude (la más grande visible con ese título), o None."""
    mejor, area = None, 0

    def cada(hwnd, _):
        nonlocal mejor, area
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            buf = ctypes.create_unicode_buffer(64)
            user32.GetWindowTextW(hwnd, buf, 64)
            if buf.value == 'Claude':
                r = rect(hwnd)
                a = (r.right - r.left) * (r.bottom - r.top)
                if a > area:
                    mejor, area = hwnd, a
        return True

    user32.EnumWindows(EnumWindowsProc(cada), 0)
    return mejor


def leer_posicion():
    try:
        p = json.loads(POSICION.read_text(encoding='utf-8'))
        return {k: float(p[k]) for k in ('fx', 'fy', 'ancho', 'alto') if k in p}
    except Exception:
        return {}


def guardar_posicion(hwnd):
    """Guarda dónde dejó Francisco el tablero, como fracción de la ventana de Claude, para que la
    próxima vez aparezca en el mismo lugar del chat aunque Claude cambie de pantalla o de tamaño.
    Si la dejó fuera de Claude, no se guarda: lo que pidió es que salga sobre el chat."""
    hc = ventana_claude()
    if not hc or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return
    c, v, s = rect(hc), rect(hwnd), dpi_de(hwnd)
    cx, cy = (v.left + v.right) / 2, (v.top + v.bottom) / 2
    if not (c.left <= cx <= c.right and c.top <= cy <= c.bottom):
        return
    ESTADO.mkdir(parents=True, exist_ok=True)
    POSICION.write_text(json.dumps({
        'fx': (cx - c.left) / max(1, c.right - c.left), 'fy': (cy - c.top) / max(1, c.bottom - c.top),
        'ancho': (v.right - v.left) / s, 'alto': (v.bottom - v.top) / s,
    }), encoding='utf-8')


def colocar(hwnd):
    """Pone el tablero sobre el chat de Claude, en la pantalla donde esté Claude. La primera vez,
    al centro de la zona del chat (a la derecha de la barra lateral); después, donde lo dejó."""
    hc = ventana_claude()
    pos = leer_posicion()
    if hc:
        c, s = rect(hc), dpi_de(hc)
        lateral = BARRA_LATERAL * s if (c.right - c.left) > 900 * s else 0
        fx = pos.get('fx', (lateral + (c.right - c.left - lateral) / 2) / max(1, c.right - c.left))
        fy = pos.get('fy', 0.5)
    else:
        c, s = area_de_trabajo(), escala()
        fx, fy = 0.5, 0.5
    w, h = int(pos.get('ancho', ANCHO) * s), int(pos.get('alto', ALTO) * s)
    x = int(c.left + fx * (c.right - c.left) - w / 2)
    y = int(c.top + fy * (c.bottom - c.top) - h / 2)
    x = max(c.left, min(x, c.right - w)) if c.right - c.left > w else x
    y = max(c.top, min(y, c.bottom - h)) if c.bottom - c.top > h else y
    # Dos veces: si cambia de pantalla con otra escala, Edge se reajusta al llegar y la segunda lo fija.
    for _ in range(2):
        user32.SetWindowPos(hwnd, HWND_TOPMOST, x, y, w, h, SWP_SHOWWINDOW | SWP_NOACTIVATE)
        time.sleep(0.06)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [('cbSize', wt.UINT), ('dwTime', wt.DWORD)]


def inactivo_s():
    """Segundos desde la última tecla o movimiento del mouse."""
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    if not user32.GetLastInputInfo(ctypes.byref(li)):
        return 0.0
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000


def titulo(hwnd):
    buf = ctypes.create_unicode_buffer(64)
    user32.GetWindowTextW(hwnd, buf, 64)
    return buf.value


def tomar_teclado(hwnd):
    """Le pasa el teclado a la ventana para que el Espacio funcione sin clic (Francisco, 2026-12-11).
    Solo si lo que está al frente es Claude y lleva 1 s sin teclear ni mover el mouse: si está escribiendo
    el próximo mensaje, o está en otra aplicación, no se lo quita. Windows bloquea SetForegroundWindow
    desde un proceso de fondo; unir la entrada con el hilo de la ventana del frente lo permite."""
    frente = user32.GetForegroundWindow()
    if frente == hwnd:
        return True
    if not frente or titulo(frente) != 'Claude' or inactivo_s() < 1.0:
        return False
    k32 = ctypes.windll.kernel32
    propio, ajeno = k32.GetCurrentThreadId(), user32.GetWindowThreadProcessId(frente, None)
    unido = bool(ajeno and ajeno != propio and user32.AttachThreadInput(propio, ajeno, True))
    try:
        user32.BringWindowToTop(hwnd)
        return bool(user32.SetForegroundWindow(hwnd))
    finally:
        if unido:
            user32.AttachThreadInput(propio, ajeno, False)


def encima(hwnd, centrar=True):
    """Siempre encima. Se muestra sin activar y después tomar_teclado() decide si le pasa el teclado."""
    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    colocar(hwnd)
    tomar_teclado(hwnd)


def leer_activos():
    try:
        datos = json.loads(ACTIVOS.read_text(encoding='utf-8'))
    except Exception:
        datos = {}
    ahora = time.time()
    return {k: v for k, v in datos.items() if isinstance(v, (int, float)) and ahora - v < VENCE_S}


def guardar_activos(datos):
    ESTADO.mkdir(parents=True, exist_ok=True)
    ACTIVOS.write_text(json.dumps(datos), encoding='utf-8')


def abrir(sesion):
    activos = leer_activos()
    activos[sesion] = time.time()
    guardar_activos(activos)
    hs = ventanas()
    if hs:
        for h in hs:
            if user32.IsIconic(h):
                user32.ShowWindow(h, 4)  # restaurar sin activar
            encima(h, centrar=False)
        print('mostrada')
        return 0
    if not PAGINA.exists():
        print('no encuentro la página: ' + str(PAGINA))
        return 2
    preparar_perfil()
    r, s = area_de_trabajo(), escala()
    x = int((r.left + (r.right - r.left - ANCHO * s) / 2) / s)
    y = int((r.top + (r.bottom - r.top - ALTO * s) / 2) / s)
    args = [edge(), '--app=' + PAGINA.as_uri(), '--user-data-dir=' + str(PERFIL),
            f'--window-size={ANCHO},{ALTO}', f'--window-position={x},{y}',
            '--no-first-run', '--no-default-browser-check', '--disable-session-crashed-bubble',
            '--allow-browser-signin=false', '--disable-sync',
            '--disable-features=msImplicitSignin,msEdgeImplicitSignIn,msEdgeSidebarV2,msHubApps,msEdgeTranslate,EdgeCollections']
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=0x00000008 | 0x00000200, close_fds=True)  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    for _ in range(80):
        time.sleep(0.1)
        hs = ventanas()
        if hs:
            encima(hs[0], centrar=True)
            print('abierta')
            return 0
    print('Edge partió pero no apareció la ventana en 8 s')
    return 1


def preparar_perfil():
    """Un perfil sin cuenta: Edge inicia sesión solo con la cuenta de Windows si se lo permite, y
    entonces sincroniza historial y favoritos en una ventana que es solo un juego (pasó el 2026-11-05)."""
    pref = PERFIL / 'Default' / 'Preferences'
    if pref.exists():
        return
    pref.parent.mkdir(parents=True, exist_ok=True)
    pref.write_text(json.dumps({
        'signin': {'allowed': False, 'allowed_on_next_startup': False},
        'sync': {'requested': False},
        'browser': {'has_seen_welcome_page': True, 'show_home_button': False},
        'profile': {'name': 'Pausa Táctica'},
    }), encoding='utf-8')


def ocultar(sesion):
    activos = leer_activos()
    activos.pop(sesion, None)
    guardar_activos(activos)
    if activos:
        print('sigue: otra sesión está pensando')
        return 0
    frente = user32.GetForegroundWindow() or 0
    tenia_foco = False
    for h in ventanas():
        tenia_foco = tenia_foco or h == frente
        guardar_posicion(h)
        user32.ShowWindow(h, SW_HIDE)
    # Si Francisco estaba jugando, el teclado vuelve a Claude y no a una ventana invisible.
    if tenia_foco:
        activar_claude()
    print('oculta')
    return 0


def activar_claude():
    hallada = []

    def cada(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(64)
            user32.GetWindowTextW(hwnd, buf, 64)
            if buf.value == 'Claude':
                hallada.append(hwnd)
                return False
        return True

    user32.EnumWindows(EnumWindowsProc(cada), 0)
    if hallada:
        user32.SetForegroundWindow(hallada[0])


def cerrar():
    guardar_activos({})
    for h in ventanas():
        user32.PostMessageW(h, WM_CLOSE, 0, 0)
    print('cerrada')
    return 0


def estado():
    hs = ventanas()
    print(json.dumps({'existe': bool(hs), 'visible': any(user32.IsWindowVisible(h) for h in hs), 'activos': list(leer_activos())}))
    return 0


if __name__ == '__main__':
    orden = sys.argv[1] if len(sys.argv) > 1 else 'estado'
    sesion = sys.argv[2] if len(sys.argv) > 2 else 'manual'
    try:
        sys.exit({'abrir': lambda: abrir(sesion), 'ocultar': lambda: ocultar(sesion), 'cerrar': cerrar, 'estado': estado}[orden]())
    except KeyError:
        print('órdenes: abrir, ocultar, cerrar, estado')
        sys.exit(2)
