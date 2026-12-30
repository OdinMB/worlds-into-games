// Plays the game's sound, whatever the browser allows (ADR-0057). Browsers refuse sound before a
// click or a key press, so everything starts with the first of those in the game, or at load where
// the browser says there has been one already. Nothing is downloaded before sound runs, nor while it
// is switched off, and the page is silent while its tab is hidden. Whatever is refused, missing or
// late is left out without a word: an effect that cannot sound within a second is dropped, never
// queued, and a file that did not come is asked for again when it is next wanted.
//
// The two tracks and what runs under them are loops that, once started, run on unheard, so a track goes
// on where it was and never starts over. A change of track is a crossfade, which waits for the new one to
// be loaded. A loop whose length the book gives is looped inside its file; any other is made seamless
// here (ADR-0063). What the world has no file for is silent: a track that is not there still ends the one
// before it.

import { COMMON, fileOf, LOOP_START, LOOPS, type Effect, type LoopName, type Track } from './files'
import { nothingYet, paced } from './pacing'
import { seamless } from './seam'
import { getSound, LOUDEST, subscribeSound } from './sound'

export interface Player {
  /** Waits for the first click or key press, once for the page. */
  start: () => void
  play: (effect: Effect) => void
  /** Has this track play from now on, or once sound starts. */
  playTrack: (track: Track) => void
  /** Silent until the page is loaded again: the page that broke has nothing to switch sound off with. */
  stop: () => void
}

/** Seconds one track takes to give way to another, and a volume to change without a click. */
const CROSSFADE_S = 3
const VOLUME_S = 0.05

/** Seconds of a loop's end blended into its start, where the book gives it no length. */
const BLEND_S = 2

/** Seconds after which an effect not ready yet comes too late. */
const LATE_S = 1

/** What lets a page start sound, and start it again where the browser has interrupted it, as iOS
 * does for a call. */
const GESTURES = ['pointerdown', 'pointerup', 'click', 'keydown'] as const

/** A volume's steps as gain: hearing is not linear. */
function gainOf(step: number): number {
  return (step / LOUDEST) ** 2
}

/** The sound graph: every source goes through a loop's own gain or the effects' to the speakers. */
interface Graph {
  context: AudioContext
  music: GainNode
  effects: GainNode
  /** The loops started so far, each under its own gain. */
  loops: Map<LoopName, GainNode>
}

function gainNode(context: AudioContext, to: AudioNode, value: number): GainNode {
  const node = context.createGain()
  node.gain.value = value
  node.connect(to)
  return node
}

function newGraph(): Graph {
  const context = new AudioContext()
  const { music, effects } = getSound()
  return {
    context,
    music: gainNode(context, context.destination, gainOf(music)),
    effects: gainNode(context, context.destination, gainOf(effects)),
    loops: new Map(),
  }
}

/** Moves a gain to `value` in about `seconds`, from wherever it is by then. */
function slide({ context }: Graph, { gain }: GainNode, value: number, seconds: number): void {
  gain.setTargetAtTime(value, context.currentTime, seconds / 4)
}

/** A copy of the sound that loops whole without a gap. */
function withoutGap(context: AudioContext, sound: AudioBuffer): AudioBuffer {
  const channels = Array.from({ length: sound.numberOfChannels }, (_, i) =>
    seamless(sound.getChannelData(i), Math.round(BLEND_S * sound.sampleRate)),
  )
  const looped = context.createBuffer(channels.length, channels[0].length, sound.sampleRate)
  channels.forEach((samples, i) => looped.copyToChannel(samples, i))
  return looped
}

/** Starts a sound that loops from now on: inside its file where its length is given, else whole. */
function startLoop(context: AudioContext, sound: AudioBuffer, seconds: number | null, to: AudioNode): void {
  const source = context.createBufferSource()
  source.loop = true
  source.connect(to)
  if (seconds === null) {
    source.buffer = withoutGap(context, sound)
    source.start(0)
  } else {
    source.buffer = sound
    source.loopStart = LOOP_START
    source.loopEnd = LOOP_START + seconds
    source.start(0, LOOP_START)
  }
}

export function createPlayer(): Player {
  /** Null until sound may start. */
  let graph: Graph | null = null
  /** The track asked for, and the one that is faded in. */
  let wanted: Track | null = null
  let playing: Track | null = null
  let past = nothingYet
  let stopped = false
  const buffers = new Map<string, Promise<AudioBuffer>>()

  function allowed(): boolean {
    return !stopped && getSound().on && document.visibilityState === 'visible'
  }

  /** The file decoded, downloaded once; one that fails is forgotten, so it is tried again. */
  function load({ context }: Graph, file: string): Promise<AudioBuffer> {
    const known = buffers.get(file)
    if (known !== undefined) return known
    const loading = fetch(file)
      .then((answer) => {
        if (!answer.ok) throw new Error(`${file}: ${answer.status}`)
        return answer.arrayBuffer()
      })
      .then((data) => context.decodeAudioData(data))
    buffers.set(file, loading)
    loading.catch(() => buffers.delete(file))
    return loading
  }

  /** The gain of a loop, started silent the first time it is asked for, or null where the world has
   * none. */
  async function loopGain(on: Graph, name: LoopName): Promise<GainNode | null> {
    const loop = LOOPS[name]
    if (loop === null) return null
    const running = on.loops.get(name)
    if (running !== undefined) return running
    const buffer = await load(on, loop.file)
    const meanwhile = on.loops.get(name)
    if (meanwhile !== undefined) return meanwhile
    const gain = gainNode(on.context, on.music, 0)
    startLoop(on.context, buffer, loop.seconds, gain)
    on.loops.set(name, gain)
    // The running loop holds what it plays. Of one made seamless that is a copy, and a minute of the
    // original would take another 20 MB or so.
    buffers.delete(loop.file)
    return gain
  }

  /** Fades the wanted track in and the one before it out, once it is loaded and if it is still the
   * one wanted by then. */
  async function changeTrack(on: Graph): Promise<void> {
    const track = wanted
    if (track === null || track === playing) return
    const gain = await loopGain(on, track)
    if (track !== wanted || track === playing) return
    const before = playing === null ? undefined : on.loops.get(playing)
    if (before !== undefined) slide(on, before, 0, CROSSFADE_S)
    if (gain !== null) slide(on, gain, 1, CROSSFADE_S)
    playing = track
  }

  async function startBackground(on: Graph): Promise<void> {
    if (on.loops.has('background')) return
    const gain = await loopGain(on, 'background')
    if (gain !== null) slide(on, gain, 1, CROSSFADE_S)
  }

  /** The wanted track with the background under it. Neither before a track is wanted: the page on which
   * the book is being opened has no gear to stop them with. */
  async function playMusic(on: Graph): Promise<void> {
    if (wanted === null) return
    await changeTrack(on).catch(() => {})
    if (allowed()) await startBackground(on).catch(() => {})
  }

  /** Everything the game needs soon, one after the other: the music first. Stops where sound is
   * switched off or the tab hidden meanwhile, and goes on once sound runs again. */
  async function loadAll(on: Graph): Promise<void> {
    await playMusic(on)
    for (const effect of COMMON) {
      if (!allowed()) return
      const file = fileOf(effect)
      if (file !== null) await load(on, file).catch(() => {})
    }
  }

  /** Starts sound, or takes it up again, where the player and the browser allow it. A browser that
   * does not leaves the context asleep, and the next gesture asks again. Where sound runs already, a
   * gesture asks again for music that did not load. */
  function wake(): void {
    if (!allowed() || typeof AudioContext === 'undefined') return
    if (graph === null) {
      const made = newGraph()
      graph = made
      made.context.addEventListener('statechange', () => {
        if (made.context.state === 'running') void loadAll(made)
      })
    }
    // Always asked for: a context told to sleep a moment ago still says that it runs.
    graph.context.resume().catch(() => {})
    if (graph.context.state === 'running') void playMusic(graph)
  }

  function sleep(): void {
    graph?.context.suspend().catch(() => {})
  }

  function wakeOrSleep(): void {
    if (allowed()) wake()
    else sleep()
  }

  function settingsChanged(): void {
    if (graph !== null) {
      const { music, effects } = getSound()
      slide(graph, graph.music, gainOf(music), VOLUME_S)
      slide(graph, graph.effects, gainOf(effects), VOLUME_S)
    }
    wakeOrSleep()
  }

  async function sound(on: Graph, file: string, effect: Effect): Promise<void> {
    const asked = performance.now()
    const late = () => performance.now() - asked > LATE_S * 1000
    // At once where sound runs. Where the browser refuses, not before it allows sound, which is late.
    await on.context.resume()
    if (late()) return
    const buffer = await load(on, file)
    if (late() || !allowed()) return
    const start = paced(past, effect, on.context.currentTime, buffer.duration)
    if (start === null) return
    past = start.past
    const source = on.context.createBufferSource()
    source.buffer = buffer
    source.connect(on.effects)
    source.start(start.at)
  }

  return {
    start() {
      for (const gesture of GESTURES) window.addEventListener(gesture, wake, { capture: true, passive: true })
      document.addEventListener('visibilitychange', wakeOrSleep)
      subscribeSound(settingsChanged)
      if (navigator.userActivation?.hasBeenActive) wake()
    },

    play(effect) {
      const file = fileOf(effect)
      if (file === null || graph === null || !allowed()) return
      void sound(graph, file, effect).catch(() => {})
    },

    playTrack(track) {
      wanted = track
      if (graph?.context.state === 'running') void playMusic(graph)
    },

    stop() {
      stopped = true
      sleep()
    },
  }
}

/** The page's own player. */
export const player = createPlayer()
