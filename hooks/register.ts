import type { EngineInterface, Register } from 'claude-code'

// pausa-tactica (TARS para Francisco, 2026-11-05). Contra el doomscrolling: cuando un turno de Claude
// pasa de 5 segundos, aparece una ventana con puzzles de ajedrez; cuando el turno termina, se oculta.
//
// Un mod no puede dibujar una ventana flotante dentro de la app (solo el panel lateral, la franja
// sobre el prompt y filas del chat), así que la ventana es de Windows: ventana/ventana.py abre Edge en
// modo aplicación con la página de web/, siempre encima, centrada la primera vez y movible a donde
// sea. Ocultar en vez de cerrar deja el puzzle donde iba. Si Claude hace una pregunta
// (AskUserQuestion o ExitPlanMode) la ventana se oculta para no taparla, y vuelve 5 s después.
// Respeta el interruptor de /mods ("pausa-tactica": false en ~/.claude/mods/switches.json).

const NAME = 'pausa-tactica'
const DELAY_MS = 5000
const ASKING_TOOLS = ['AskUserQuestion', 'ExitPlanMode']

let home = ''
let sid = ''
let script = ''
let python: string[] | null = null
let active = false
let asking = false
let shown = false
let wait: { cancel: () => void } | null = null

const slash = (p: string) => p.replace(/\\/g, '/').replace(/\/+$/, '')

async function log($: EngineInterface, where: string, err: unknown) {
  try {
    const file = `${home}/.claude/mods-logs/${NAME}.log`
    let old = ''
    if (await $.fs.exists(file).catch(() => false)) old = String(await $.fs.read(file))
    const msg = err instanceof Error ? err.message : String(err)
    await $.fs.write(file, `${old}${new Date(await $.clock.now()).toISOString()} ${where}: ${msg}\n`.slice(-30_000))
  } catch {
    // No queda dónde avisar.
  }
}

// El comando de Python cambia según la máquina: en PapaDuquesa3000 es `python`; en el notebook,
// el de Anaconda. Se prueba ejecutándolo, nunca se asume.
async function findPython($: EngineInterface) {
  if (python) return python
  const candidates: string[][] = [['python'], ['py', '-3'], [`${home}/anaconda3/python.exe`]]
  for (const c of candidates) {
    try {
      const r = await $.process.run([...c, '-c', 'import ctypes, sys; print(sys.version_info[0])'], { timeoutMs: 10_000 })
      if (r.exitCode === 0 && r.stdout.trim() === '3') {
        python = c
        return c
      }
    } catch {
      // Ese no está; el siguiente.
    }
  }
  return null
}

async function isOff($: EngineInterface) {
  try {
    const file = `${home}/.claude/mods/switches.json`
    if (!(await $.fs.exists(file))) return false
    const json = JSON.parse(String(await $.fs.read(file))) as Record<string, unknown>
    return json[NAME] === false
  } catch {
    return false
  }
}

async function helper($: EngineInterface, args: string[]) {
  const py = await findPython($)
  if (!py) {
    await log($, 'python', 'no encontré un Python 3 que funcione')
    return false
  }
  const r = await $.process.run([...py, script, ...args], { timeoutMs: 20_000 })
  if (r.exitCode !== 0) await log($, args[0] ?? 'ventana', `${r.exitCode} ${r.stdout} ${r.stderr}`.trim())
  return r.exitCode === 0
}

function cancelWait() {
  wait?.cancel()
  wait = null
}

async function show($: EngineInterface, manual = false) {
  if (!manual && (await isOff($))) return
  shown = true
  await helper($, ['abrir', sid]).catch(err => log($, 'abrir', err))
}

async function hide($: EngineInterface) {
  cancelWait()
  if (!shown) return
  shown = false
  await helper($, ['ocultar', sid]).catch(err => log($, 'ocultar', err))
}

function schedule($: EngineInterface) {
  cancelWait()
  if (asking) return
  wait = $.clock.after(DELAY_MS, () => {
    wait = null
    if (active && !asking) void show($)
  })
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    try {
      const env = (await $.env.get('USERPROFILE').catch(() => undefined)) || (await $.env.get('HOME').catch(() => undefined)) || ''
      home = slash(env)
      script = `${slash($.plugin.root)}/ventana/ventana.py`
      sid = await $.session.id()
      await $.command.register({ name: 'ajedrez', description: 'Abre ahora la ventana de puzzles de ajedrez (Pausa Táctica)', immediate: true })
    } catch (err) {
      await log($, 'session start', err)
    }
    return next(e)
  })

  on('command.run', { command: 'ajedrez' }, async $ => {
    const ok = await helper($, ['abrir', sid]).catch(() => false)
    shown = shown || ok
    return { text: ok ? 'Abrí Pausa Táctica. Se oculta cuando Claude termina su próximo turno, o ciérrala con la X.' : 'No pude abrir la ventana. Revisa ~/.claude/mods-logs/pausa-tactica.log' }
  })

  // Solo el turno principal: los subagentes tienen sus propios turnos dentro del mismo trabajo.
  on('turn.start', async ($, e, next) => {
    if (e.agentId === undefined) {
      active = true
      schedule($)
    }
    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    if (e.agentId === undefined) {
      active = false
      void hide($)
    }
    return next(e)
  })

  // Una pregunta de Claude espera a Francisco: la ventana no puede taparla.
  for (const tool of ASKING_TOOLS) {
    on('tool.call', { tool }, async ($, e, next) => {
      asking = true
      await hide($)
      try {
        return await next(e)
      } finally {
        asking = false
        if (active) schedule($)
      }
    })
  }

  on('session.end', async ($, e, next) => {
    active = false
    await hide($)
    return next(e)
  })
}
