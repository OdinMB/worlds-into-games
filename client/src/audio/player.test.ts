// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { fileOf, LOOPS, type Effect, type LoopName, type Track } from './files'
import type { Player } from './player'
import { seamless } from './seam'

const lively: Track = 'road'
const quiet: Track = 'reading'
const choice: Effect = { kind: 'choice' }
const musicOf = (name: LoopName) => LOOPS[name]!.file

/** A gain as the browser's, remembering what it was last told to move to. */
class FakeGain {
  target = 1
  to: FakeGain | null = null
  readonly gain: { value: number; setTargetAtTime: (value: number) => void }
  constructor() {
    const set = (value: number) => {
      this.target = value
    }
    this.gain = Object.defineProperty({ value: 1, setTargetAtTime: set }, 'value', { set })
  }
  connect(to: FakeGain) {
    this.to = to
  }
}

/** A stereo buffer at a hundred samples a second: a decoded file, or one the player makes. */
class FakeBuffer {
  readonly numberOfChannels = 2
  readonly sampleRate = 100
  readonly file: string
  readonly channels: Float32Array[]
  constructor(file: string, channels: Float32Array[]) {
    this.file = file
    this.channels = channels
  }
  get length() {
    return this.channels[0].length
  }
  get duration() {
    return this.length / this.sampleRate
  }
  getChannelData(channel: number) {
    return this.channels[channel]
  }
  copyToChannel(samples: Float32Array, channel: number) {
    this.channels[channel] = samples
  }
}

/** What every file sounds like: ten seconds, rising on the left and falling on the right. */
const LEFT = Float32Array.from({ length: 1000 }, (_, i) => i / 1000)
const RIGHT = Float32Array.from({ length: 1000 }, (_, i) => 1 - i / 1000)

/** A sound started: which file, what is in it, through which gain, and when. */
interface Started {
  file: string
  channels: Float32Array[]
  gain: FakeGain
  at: number
  loop: { loop: boolean; start: number; end: number }
}

/** What the browser does as the player asks: whether it lets sound start, and what has sounded. */
let browser: {
  refuses: boolean
  contexts: FakeContext[]
  started: Started[]
  /** The answer to a file, where it is not the file itself at once. */
  answers: Map<string, () => Promise<Response>>
}

class FakeContext extends EventTarget {
  state: 'suspended' | 'running' = 'suspended'
  readonly destination = new FakeGain()
  private readonly born = performance.now()
  constructor() {
    super()
    browser.contexts.push(this)
  }
  get currentTime() {
    return (performance.now() - this.born) / 1000
  }
  private turn(state: 'suspended' | 'running') {
    if (this.state === state) return
    this.state = state
    this.dispatchEvent(new Event('statechange'))
  }
  resume() {
    if (browser.refuses) return Promise.reject(new DOMException('no gesture', 'NotAllowedError'))
    this.turn('running')
    return Promise.resolve()
  }
  suspend() {
    this.turn('suspended')
    return Promise.resolve()
  }
  createGain() {
    return new FakeGain()
  }
  createBufferSource() {
    const source = {
      buffer: new FakeBuffer('', []),
      loop: false,
      loopStart: 0,
      loopEnd: 0,
      gain: new FakeGain(),
      connect(to: FakeGain) {
        source.gain = to
      },
      start(at: number) {
        const loop = { loop: source.loop, start: source.loopStart, end: source.loopEnd }
        const { file, channels } = source.buffer
        browser.started.push({ file, channels, gain: source.gain, at, loop })
      },
    }
    return source
  }
  createBuffer(channels: number, length: number) {
    return new FakeBuffer('made', Array.from({ length: channels }, () => new Float32Array(length)))
  }
  decodeAudioData(data: ArrayBuffer) {
    return Promise.resolve(new FakeBuffer(new TextDecoder().decode(data), [LEFT, RIGHT]))
  }
}

const fetched = vi.fn((file: string) => (browser.answers.get(file) ?? (() => Promise.resolve(new Response(file))))())

let hidden = false
/** Takes a test's player off the page, where it otherwise listens for good. */
let leaving: AbortController

beforeEach(() => {
  vi.useFakeTimers()
  browser = { refuses: false, contexts: [], started: [], answers: new Map() }
  hidden = false
  leaving = new AbortController()
  fetched.mockClear()
  localStorage.clear()
  vi.stubGlobal('AudioContext', FakeContext)
  vi.stubGlobal('fetch', fetched)
  vi.spyOn(document, 'visibilityState', 'get').mockImplementation(() => (hidden ? 'hidden' : 'visible'))
  for (const target of [window, document] as EventTarget[]) {
    const listen = target.addEventListener.bind(target)
    vi.spyOn(target, 'addEventListener').mockImplementation((type, listener, options) =>
      listen(type, listener, { ...(options as AddEventListenerOptions), signal: leaving.signal }),
    )
  }
})

afterEach(() => {
  vi.doUnmock('./files')
  leaving.abort()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

/** Has the next page show another world: one without a Set out sound, with these loops in place of
 * Salt Caravan's. */
function otherWorld(loops: Partial<typeof LOOPS>) {
  vi.doMock('./files', async (original) => {
    const real = await original<typeof import('./files')>()
    const fileOf = (effect: Effect) => (effect.kind === 'set-out' ? null : real.fileOf(effect))
    return { ...real, fileOf, LOOPS: { ...real.LOOPS, ...loops } }
  })
}

/** A page just loaded, the lively track asked for, over a fresh copy of the settings. */
async function page(): Promise<{ player: Player; sound: typeof import('./sound') }> {
  vi.resetModules()
  const sound = await import('./sound')
  const { createPlayer } = await import('./player')
  const player = createPlayer()
  player.playTrack(lively)
  player.start()
  return { player, sound }
}

/** Lets `ms` pass, and every promise that can settle do so. */
const pass = (ms = 0) => vi.advanceTimersByTimeAsync(ms)

async function press() {
  window.dispatchEvent(new Event('pointerdown'))
  await pass()
}

async function setHidden(value: boolean) {
  hidden = value
  document.dispatchEvent(new Event('visibilitychange'))
  await pass()
}

const startsOf = (file: string) => browser.started.filter((started) => started.file === file)
const levelOf = (name: LoopName) => startsOf(musicOf(name))[0]?.gain.target
const asksFor = (file: string) => fetched.mock.calls.filter(([asked]) => asked === file).length

describe('starting', () => {
  it('makes no sound and downloads nothing before a click or a key press', async () => {
    const { player } = await page()
    player.play(choice)
    await pass(5000)
    expect(browser.contexts).toEqual([])
    expect(fetched).not.toHaveBeenCalled()
    await press()
    expect(levelOf(lively)).toBe(1)
    expect(levelOf('background')).toBe(1)
  })

  it('downloads nothing while sound is off, until it is switched on', async () => {
    localStorage.setItem('salt-caravan.sound', JSON.stringify({ on: false }))
    const { player, sound } = await page()
    await press()
    player.play(choice)
    await pass(5000)
    expect(fetched).not.toHaveBeenCalled()
    sound.setSound({ on: true })
    await pass()
    expect(levelOf(lively)).toBe(1)
  })

  it('downloads nothing more once sound is switched off, and the rest once it is on again', async () => {
    const { sound } = await page()
    const file = musicOf(lively)
    let arrive = () => {}
    browser.answers.set(file, () => new Promise((resolve) => (arrive = () => resolve(new Response(file)))))
    await press()
    sound.setSound({ on: false })
    arrive()
    await pass()
    expect(fetched.mock.calls).toEqual([[file]])
    sound.setSound({ on: true })
    await pass()
    expect(levelOf('background')).toBe(1)
    expect(asksFor(fileOf(choice)!)).toBe(1)
  })

  it('raises nothing where the browser refuses, downloads nothing, and tries again on the next press', async () => {
    browser.refuses = true
    await page()
    await press()
    expect(fetched).not.toHaveBeenCalled()
    browser.refuses = false
    await press()
    expect(levelOf(lively)).toBe(1)
    expect(browser.contexts).toHaveLength(1)
  })

  it('is silent where the browser knows no Web Audio', async () => {
    vi.stubGlobal('AudioContext', undefined)
    const { player } = await page()
    await press()
    player.play(choice)
    await pass()
    expect(browser.started).toEqual([])
  })
})

describe('the music', () => {
  it('loops inside its file for exactly its length, where the book gives one', async () => {
    await page()
    await press()
    const [{ loop, channels }] = startsOf(musicOf(lively))
    expect(loop).toEqual({ loop: true, start: 0.5, end: 0.5 + LOOPS[lively]!.seconds! })
    expect(channels).toEqual([LEFT, RIGHT])
  })

  it('loops whole, its last two seconds blended into its first, where the book gives no length', async () => {
    otherWorld({ road: { file: '/any-generator.mp3', seconds: null }, background: null })
    await page()
    await press()
    const [started, ...others] = browser.started
    expect(others).toEqual([])
    expect(started.loop).toEqual({ loop: true, start: 0, end: 0 })
    expect(started.channels).toEqual([seamless(LEFT, 200), seamless(RIGHT, 200)])
    expect(started.gain.target).toBe(1)
  })

  it('starts with the first track asked for, what runs under it too: not while the book is still being opened', async () => {
    vi.resetModules()
    const { createPlayer } = await import('./player')
    const player = createPlayer()
    player.start()
    await press()
    expect(browser.started).toEqual([])
    player.playTrack(quiet)
    await pass()
    expect(levelOf(quiet)).toBe(1)
    expect(levelOf('background')).toBe(1)
  })

  it('is not started again by asking for the track that plays, or for one that has played', async () => {
    const { player } = await page()
    await press()
    player.playTrack(lively)
    player.playTrack(quiet)
    await pass()
    player.playTrack(lively)
    await pass()
    expect(startsOf(musicOf(lively))).toHaveLength(1)
    expect(startsOf(musicOf(quiet))).toHaveLength(1)
    expect([asksFor(musicOf(lively)), asksFor(musicOf(quiet))]).toEqual([1, 1])
    expect([levelOf(lively), levelOf(quiet)]).toEqual([1, 0])
  })

  it('crosses from one track to the other, what runs under them staying', async () => {
    const { player } = await page()
    await press()
    player.playTrack(quiet)
    await pass()
    expect([levelOf(lively), levelOf(quiet)]).toEqual([0, 1])
    expect(levelOf('background')).toBe(1)
  })

  it('plays the old track on until the new one is there, and leaves out one no longer wanted', async () => {
    const { player } = await page()
    await press()
    const file = musicOf(quiet)
    let arrive = () => {}
    browser.answers.set(file, () => new Promise((resolve) => (arrive = () => resolve(new Response(file)))))
    player.playTrack(quiet)
    await pass(2000)
    expect(levelOf(lively)).toBe(1)
    player.playTrack(lively)
    arrive()
    await pass()
    expect(levelOf(lively)).toBe(1)
    expect(levelOf(quiet) ?? 0).toBe(0)
  })

  it.each([
    ['cannot be reached', () => Promise.reject<Response>(new TypeError('offline'))],
    ['has it no more', () => Promise.resolve(new Response('', { status: 404 }))],
  ])('is asked for again when next wanted, where the server %s', async (_, answer) => {
    const { player } = await page()
    await press()
    browser.answers.set(musicOf(quiet), answer)
    player.playTrack(quiet)
    await pass()
    expect(levelOf(lively)).toBe(1)
    browser.answers.clear()
    player.playTrack(quiet)
    await pass()
    expect(asksFor(musicOf(quiet))).toBe(2)
    expect(levelOf(quiet)).toBe(1)
  })
})

describe('a sound the world has no file for', () => {
  it('leaves silence where it is a track, and the other one comes back after it', async () => {
    otherWorld({ [quiet]: null })
    const { player } = await page()
    await press()
    player.playTrack(quiet)
    await pass()
    expect(levelOf(lively)).toBe(0)
    expect(levelOf('background')).toBe(1)
    player.playTrack(lively)
    await pass()
    expect(levelOf(lively)).toBe(1)
    expect(startsOf(musicOf(lively))).toHaveLength(1)
  })

  it('stops none of the others, with no music at all', async () => {
    otherWorld({ road: null, reading: null, background: null })
    const { player } = await page()
    await press()
    player.play({ kind: 'set-out' })
    player.play(choice)
    await pass()
    expect(browser.started.map(({ file }) => file)).toEqual([fileOf(choice)])
    const shared = (['choice', 'page-turn', 'gained', 'lost', 'grave'] as const).map((kind) => fileOf({ kind }))
    expect(fetched.mock.calls.flat()).toEqual(shared)
  })
})

describe('a hidden tab, and sound switched off', () => {
  it('are silent, and the music goes on where it was', async () => {
    const { player, sound } = await page()
    await press()
    const [context] = browser.contexts
    await setHidden(true)
    expect(context.state).toBe('suspended')
    player.play(choice)
    await pass()
    expect(context.state).toBe('suspended')
    await setHidden(false)
    expect(context.state).toBe('running')
    sound.setSound({ on: false })
    expect(context.state).toBe('suspended')
    await setHidden(true)
    await setHidden(false)
    await press()
    expect(context.state).toBe('suspended')
    sound.setSound({ on: true })
    await pass()
    expect(context.state).toBe('running')
    expect(startsOf(musicOf(lively))).toHaveLength(1)
    expect(startsOf(fileOf(choice)!)).toEqual([])
  })
})

it('is silent for good once stopped, whatever is pressed or switched', async () => {
  const { player, sound } = await page()
  await press()
  const [context] = browser.contexts
  player.stop()
  expect(context.state).toBe('suspended')
  await press()
  sound.setSound({ on: true })
  player.play(choice)
  await pass()
  expect(context.state).toBe('suspended')
  expect(startsOf(fileOf(choice)!)).toEqual([])
})

describe('the volumes', () => {
  it('are heard as squares of their steps, each on its own', async () => {
    const { player, sound } = await page()
    await press()
    player.play(choice)
    await pass()
    const music = startsOf(musicOf(lively))[0].gain.to!
    const effects = startsOf(fileOf(choice)!)[0].gain
    expect(music.target).toBeCloseTo(0.36)
    expect(effects.target).toBeCloseTo(0.64)
    sound.setSound({ music: 0 })
    expect(music.target).toBe(0)
    expect(effects.target).toBeCloseTo(0.64)
    sound.setSound({ effects: 5 })
    expect(effects.target).toBeCloseTo(0.25)
  })
})

describe('an effect', () => {
  it('sounds with the very press that lets sound start', async () => {
    const { player } = await page()
    window.dispatchEvent(new Event('keydown'))
    player.play(choice)
    await pass()
    expect(startsOf(fileOf(choice)!)).toHaveLength(1)
  })

  it('is dropped where it would come more than a second late', async () => {
    const { player } = await page()
    await press()
    const musa: Effect = { kind: 'crew', member: 'musa' }
    const file = fileOf(musa)!
    browser.answers.set(file, () => new Promise((resolve) => setTimeout(() => resolve(new Response(file)), 1100)))
    player.play(musa)
    await pass(3000)
    expect(startsOf(file)).toEqual([])
    // Not heard, so it does not count towards how often he sounds.
    player.play(musa)
    await pass()
    expect(startsOf(file)).toHaveLength(1)
  })

  it('is paced: an encounter comes when the Set out sound has ended, all ten seconds of it', async () => {
    const { player } = await page()
    await press()
    const setOut: Effect = { kind: 'set-out' }
    const encounter: Effect = { kind: 'encounter', challenge: 'white-crust' }
    player.play(setOut)
    await pass()
    player.play(encounter)
    await pass()
    expect(startsOf(fileOf(encounter)!)[0].at).toBeCloseTo(startsOf(fileOf(setOut)!)[0].at + 10)
  })

  it('waits for nothing where the world has no Set out sound', async () => {
    otherWorld({})
    const { player } = await page()
    await press()
    player.play({ kind: 'set-out' })
    player.play({ kind: 'encounter', challenge: 'white-crust' })
    await pass()
    const [encounter] = startsOf(fileOf({ kind: 'encounter', challenge: 'white-crust' })!)
    expect(encounter.at).toBeLessThan(1)
  })
})
