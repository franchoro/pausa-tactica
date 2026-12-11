import { expect, mock, test } from 'claude-code/testing'

type On = Parameters<Parameters<typeof test>[1]>[1]

// Lo que el mod le pide al ayudante: "abrir s1", "ocultar s1". El chequeo de Python se ignora.
function engine(on: On, calls: string[], switches?: string) {
  mock.env(on, { USERPROFILE: 'C:\\Users\\prueba' })
  on('session.id', () => ({ value: 's1' }))
  on('command.register', () => ({ value: { command: 'ajedrez' } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('turn.start', (_, e) => ({ turnId: e.turnId }))
  on('turn.complete', (_, e) => ({ text: e.answer }))
  on('fs.exists', (_, e) => ({ value: !!switches && e.path.endsWith('switches.json') }))
  on('fs.read', () => ({ value: switches ?? '' }))
  on('fs.write', () => ({ value: undefined }))
  on('process.run', (_, e) => {
    const argv = e.argv
    if (argv.includes('-c')) return { value: { exitCode: 0, stdout: '3\n', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
    calls.push(argv.slice(-2).join(' '))
    return { value: { exitCode: 0, stdout: 'ok', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  on('tool.call', () => ({ result: {} }))
}

const done = (turnId: string) => ({ turnId, answer: 'listo', text: 'listo', durationMs: 1, isAborted: false, reason: 'answer' as const })

test('abre a los 5 s de trabajo y se oculta al terminar el turno', async ($, on) => {
  const calls: string[] = []
  engine(on, calls)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.turn.start({ turnId: 't1', text: 'hola' })
  await clock.advance(4000)
  expect(calls).toHaveLength(0)
  await clock.advance(1500)
  expect(calls).toEqual(['abrir s1'])
  await $.turn.complete(done('t1'))
  await clock.advance(0)
  expect(calls).toEqual(['abrir s1', 'ocultar s1'])
})

test('una respuesta de menos de 5 s no abre nada', async ($, on) => {
  const calls: string[] = []
  engine(on, calls)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.turn.start({ turnId: 't1', text: 'hola' })
  await clock.advance(3000)
  await $.turn.complete(done('t1'))
  await clock.advance(5000)
  expect(calls).toHaveLength(0)
})

test('los turnos de subagentes no cuentan', async ($, on) => {
  const calls: string[] = []
  engine(on, calls)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.turn.start({ turnId: 'a1', text: 'x', agentId: 'agente' })
  await clock.advance(6000)
  expect(calls).toHaveLength(0)
})

test('si Claude pregunta, la ventana se oculta y vuelve 5 s después de la respuesta', async ($, on) => {
  const calls: string[] = []
  engine(on, calls)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.turn.start({ turnId: 't1', text: 'hola' })
  await clock.advance(5500)
  await $.tool.call({ tool: 'AskUserQuestion', questions: [] } as never)
  expect(calls).toEqual(['abrir s1', 'ocultar s1'])
  await clock.advance(5500)
  expect(calls).toEqual(['abrir s1', 'ocultar s1', 'abrir s1'])
})

test('apagado en /mods no abre solo', async ($, on) => {
  const calls: string[] = []
  engine(on, calls, '{ "pausa-tactica": false }')
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.turn.start({ turnId: 't1', text: 'hola' })
  await clock.advance(6000)
  expect(calls).toHaveLength(0)
})

test('/ajedrez la abre a mano', async ($, on) => {
  const calls: string[] = []
  engine(on, calls)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  const out = await $.command.run({ command: 'ajedrez', args: '' })
  expect(calls).toEqual(['abrir s1'])
  expect(JSON.stringify(out)).toContain('Abrí Pausa Táctica')
})
