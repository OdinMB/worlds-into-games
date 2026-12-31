// Type that gives way to its page: a placard whose words grow over a run (what the crew know, once
// recon has turned things up) is set at its full size where that fits, and smaller in small steps
// where its foot would pass the page's. Measured, since the opening above it takes its own room and
// each world has its own faces. The size is the custom property `--fit`, a share of the full size,
// which the placard's own style reads.

import { useLayoutEffect, useRef, type RefObject } from 'react'

/** The shares tried, largest first; the last is kept where nothing fits. */
const STEPS = [1, 0.94, 0.88, 0.82, 0.76, 0.7]

/** The first share at which it fits, or the smallest. */
export function firstFit(fits: (share: number) => boolean, steps: readonly number[] = STEPS): number {
  return steps.find(fits) ?? steps[steps.length - 1]
}

/** Sizes the nearest `selector` around the returned ref to its page, again whenever the page changes
 * size, a face arrives or its words change. Around a ref outside such an element it does nothing (the
 * same words in a reading, which scrolls). */
export function useFit<E extends HTMLElement>(selector: string): RefObject<E | null> {
  const ref = useRef<E>(null)
  useLayoutEffect(() => {
    const placard = ref.current?.closest<HTMLElement>(selector)
    const page = placard?.closest<HTMLElement>('.page')
    if (!placard || !page) return
    const fit = () => {
      const foot = page.clientHeight - parseFloat(getComputedStyle(page).paddingBottom)
      const share = firstFit((tried) => {
        placard.style.setProperty('--fit', String(tried))
        // laid-out boxes, which the placard's tilt and a turning leaf leave alone; both are rounded to whole
        // pixels, so a placard that just fits can seem a pixel too long
        return placard.offsetTop + placard.offsetHeight <= foot + 1.5
      })
      placard.style.setProperty('--fit', String(share))
    }
    fit()
    if (typeof ResizeObserver === 'undefined') return
    const resized = new ResizeObserver(fit)
    resized.observe(page)
    // each time faces have arrived: `ready` alone can be over before the page has asked for its own
    document.fonts?.addEventListener('loadingdone', fit)
    return () => {
      resized.disconnect()
      document.fonts?.removeEventListener('loadingdone', fit)
    }
  })
  return ref
}
