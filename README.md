# pausa-tactica

Mod para **Claude Code** contra el doomscrolling. Cuando un turno de Claude pasa de 5 segundos aparece
una ventana flotante con dos pestañas, y cuando el turno termina se oculta. La idea es no tomar el
teléfono mientras Claude trabaja.

- **Ajedrez:** 7.500 puzzles de Lichess de 0 a 2400 (mates, aperturas, medio juego y finales), con un
  rating propio que sube y baja. Pones tu Elo y los puzzles salen de tu rating más y menos 400.
- **Tecleo:** un curso de mecanografía al tacto de 685 lecciones, de la fila guía a los niveles
  avanzados, con teclado de colores, manos que muestran qué dedo va en cada tecla y el avance guardado.
  Textos en español o inglés; teclado latinoamericano, de España o estadounidense.

> *English:* a Claude Code mod that opens a floating window with chess puzzles and touch-typing lessons
> whenever Claude works for more than 5 seconds, and hides it when the turn ends. Windows only. The
> interface is in Spanish; the typing lessons can be in English.

Licencia MIT. Los puzzles vienen de la [base abierta de Lichess](https://database.lichess.org/#puzzles) (CC0).

## Requisitos

- **Windows 10 u 11**, con **Microsoft Edge** (viene con Windows) y **Python 3** en el PATH (`python` o
  `py -3`). La ventana es de Windows: en Mac o Linux el mod no hace nada.
- **Claude Code** 2.1.275 o posterior (app de escritorio o terminal).
- Internet: la página carga `chess.js` y las fuentes desde un CDN.

## Instalación

En Claude Code:

```
/plugin install pausa-tactica --marketplace franchoro/pausa-tactica
```

Reinicia Claude. La primera vez la ventana te pregunta tu Elo (si no lo sabes, deja 1000), y la primera
vez que abras la pestaña **Tecleo** te pregunta el idioma de los textos y tu
teclado (y lo comprueba con la tecla que está a la izquierda del 1). Se cambia después en ☰.

## Cómo se ve y cómo se usa

- Es una **ventana de Windows** flotante, siempre encima, que aparece **sobre el chat de Claude, en la
  pantalla donde esté Claude** (con dos monitores, la primera versión salía al centro de la pantalla
  principal; corregido el 2026-11-05). La primera vez va al centro de la zona del chat, a la derecha
  de la barra lateral. Si la mueves, al ocultarse guarda ese lugar como fracción de la ventana de
  Claude (`~/.claude/mods-state/pausa-tactica/posicion.json`) y la próxima vez aparece ahí, aunque
  Claude cambie de pantalla o de tamaño. Si la dejas fuera de Claude, no se guarda.
- **Toma el teclado al aparecer** (desde el 2026-12-11, para que el Espacio funcione sin clic), pero solo
  si Claude está al frente y llevas 1 s sin teclear ni mover el mouse: si estás escribiendo el próximo
  mensaje, o estás en otra aplicación, aparece sin quitártelo y un clic la activa. Para escribir en
  Claude con la ventana a la vista, haz clic en Claude.
- Al terminar el turno se oculta y el foco vuelve a Claude. El puzzle queda donde iba.
- Si Claude te hace una pregunta (`AskUserQuestion`, `ExitPlanMode`), se oculta para no taparla y
  vuelve 5 segundos después de que respondas.
- `/ajedrez` la abre a mano.
- **Espacio** pasa al siguiente puzzle cuando terminas uno (también Enter o →).
- **Tu Elo:** clic en tu rating (arriba a la derecha) para escribirlo. Los puzzles salen de tu rating
  menos 400 a más 400, y como el rating sube y baja con cada puzzle, el rango se mueve con él. Si en el
  rango hay muy pocos (un Elo muy alto o muy bajo), salen los 300 más cercanos. **Sin rango** vuelve a
  sacarlos de todos. Los vistos se cuentan por rango: cuando terminas los de tu rango, esos vuelven.
- Se prende y apaga en `/mods` (`"pausa-tactica": false` en `~/.claude/mods/switches.json`).
  Apagado no abre solo, pero `/ajedrez` sigue funcionando.

## Tecleo

- **El curso:** las 685 lecciones del curso 3 de TypingClub/EdClub, con sus secciones, el orden de las
  teclas, los tipos de lección y las metas de velocidad (de 12 a 75 ppm). En español con teclado
  latinoamericano y tildes activadas suma "Tildes y signos del español" (697 en total). **Solo se copió
  la estructura:** los textos son originales y el diseño es propio.
- **Teclado:** detecta si Windows está en latinoamericano o en estadounidense
  (`navigator.keyboard.getLayoutMap()`), y se cambia a mano en ☰. Cada tecla lleva el color de su dedo.
- **Manos encima del teclado:** las puntas descansan en A S D F / J K L Ñ y los pulgares en la barra; el
  dedo que toca se pinta y se estira hasta su tecla (también el meñique del Shift y el pulgar del AltGr).
- **Al escribir:** el cursor no avanza si te equivocas (el error cuenta una vez), Backspace no hace nada,
  y el tiempo solo corre mientras escribes. Estrellas: 3 con 97 % de precisión y la meta de la sección.
  Los juegos duran 45 s; la práctica dinámica usa las teclas donde más te equivocas.
- **Espacio** empieza las lecciones que traen explicación y pasa a la siguiente al terminar (espera medio
  segundo, para que el último golpe no se salte el resultado). R repite. Esc abre el menú.
- **Memoria:** todo se guarda en el `localStorage` del perfil de Edge de la ventana (clave
  `pausa-tactica-tecleo-v1`): la lección en curso con la posición dentro de ella, estrellas y récords
  por lección, y aciertos y errores por tecla. Al volver, sigue donde quedaste.
- **Textos:** `fuente/tecleo/{es,en}_{base,avanzado}.json`. Las reglas que siguieron los agentes que los
  escribieron están en `fuente/tecleo/ENCARGO.md` (qué caracteres permite cada nivel, largos, temas).
  `validar.py` revisa un archivo contra esas reglas y `unir.py` arma los del español desde `partes/`.
- **Pausa:** la lección espera un Espacio cada vez que la ventana vuelve a recibir el teclado; hasta ahí
  ninguna tecla cuenta, así un golpe que iba para Claude no se anota como error. Si la ventana no tiene
  el teclado (estabas escribiendo en Claude), el Espacio no le llega: un clic en ella sirve igual.

## Por qué una ventana de Windows y no un panel de Claude

Un mod no puede dibujar una ventana flotante dentro de la app: solo tiene el panel lateral (que
achica el chat), la franja sobre el prompt y filas del chat. Francisco pidió explícitamente que no
fuera el panel lateral. Por eso `ventana/ventana.py` abre **Edge en modo aplicación** con la página
de `web/` y la deja encima con la API de Windows (solo `ctypes`, sin paquetes extra).

## Piezas

| Archivo | Qué hace |
|---|---|
| `hooks/register.ts` | Los hooks: `turn.start` agenda la ventana a los 5 s, `turn.complete` la oculta |
| `hooks/register.test.ts` | 6 pruebas (`claude plugin test`) |
| `ventana/ventana.py` | `abrir <sesión>`, `ocultar <sesión>`, `cerrar`, `estado` |
| `publicar.py` | Sube los cambios a GitHub (ver abajo) |
| `web/pausa-tactica.html` | La página que abre la ventana (generada, no editar a mano) |
| `fuente/plantilla.html` | El código de la página: aquí van las mejoras |
| `fuente/lichess.json` | Los 250 puzzles originales (base abierta de Lichess, CC0, rating 800 a 1600) |
| `fuente/lichess_lote2.json` | 2.000 más (2026-12-10): 8 tramos de 100 puntos × 250, con mates, aperturas, medio juego y finales |
| `fuente/lichess_lote3.json` | 5.250 más (2026-12-11): 2.500 de 0 a 800, 2.500 de 1600 a 2400 y 250 de 800 a 1600. Bajo 700 se usa un filtro de calidad más suave, porque con el del lote 2 casi no hay |
| `fuente/armar.py` | Une la plantilla, todos los `lichess*.json` y los textos de tecleo en `web/` y en `fuente/artefacto.html` |
| `fuente/bajar_lichess.py`, `bajar_lichess_lote2.py`, `bajar_lichess_lote3.py` | Cómo se bajaron los puzzles (Hugging Face, `Lichess/chess-puzzles`) |
| `fuente/tecleo/` | Textos del curso de tecleo, el encargo, `validar.py` y `unir.py` |

**Para mejorar la página:** editar `fuente/plantilla.html` y correr `python fuente/armar.py`, que
regenera `web/pausa-tactica.html`.

## Detalles que costaron

- **Perfil propio sin cuenta.** La primera prueba abrió Edge con un perfil nuevo y Edge inició sesión
  solo con la cuenta de Windows de Francisco y empezó a sincronizar. Ahora el perfil
  (`~/.claude/mods-state/pausa-tactica/perfil-edge`) nace con `signin.allowed: false` y Edge corre con
  `--allow-browser-signin=false --disable-sync`. Verificado: cero cuentas en el perfil.
- **`SetWindowPos` necesita `argtypes`.** Sin ellos ctypes pasa `HWND_TOPMOST` (-1) como entero de
  32 bits y en 64 bits la ventana no queda encima.
- **Darle el teclado desde un proceso de fondo.** Windows bloquea `SetForegroundWindow` si quien lo pide
  no está al frente; `tomar_teclado()` une su entrada con el hilo de Claude (`AttachThreadInput`) y ahí sí.
- **Varias sesiones a la vez.** `ventana.py` anota qué sesiones están pensando en
  `~/.claude/mods-state/pausa-tactica/activos.json` y solo oculta cuando terminan todas.
- **Python según la máquina.** El mod prueba `python`, `py -3` y `~/anaconda3/python.exe`, en ese orden.
- **Filtrar puzzles por tema en Hugging Face no funciona:** el endpoint `filter` responde 422 con
  `list_contains` y similares sobre `Themes`. Las aperturas se sacaron con `"OpeningTags" IS NOT NULL` y
  el resto se clasificó en Python.
- **edclub.com sin sesión sale en blanco:** la estructura del curso se leyó en typingclub.com (es el mismo).
- Necesita internet: la página carga `chess.js` y las fuentes desde CDN.
- Errores en `~/.claude/mods-logs/pausa-tactica.log`.

## Mantener el repositorio

El repositorio es `https://github.com/franchoro/pausa-tactica`. Para subir una actualización:

1. Cambia la página en `fuente/plantilla.html`, corre `python fuente/armar.py` y prueba.
2. Sube la versión en `.claude-plugin/plugin.json` y en `.claude-plugin/marketplace.json` (las dos iguales).
3. `python publicar.py "qué cambió"`. Sin mensaje (`python publicar.py --ver`) solo muestra qué se subiría.

`publicar.py` también sirve en otro computador: si la carpeta llegó sin `.git` (el respaldo del arnés no
lo lleva), primero la conecta al repositorio sin tocar los archivos.
