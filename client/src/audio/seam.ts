/** The samples of a sound that loops whole without a gap: its last `overlap` samples are blended into its
 * first ones, so it is shorter by as much, and after its last sample comes the one that followed it
 * before. The silence an mp3 is padded with at both ends lies where the blend is all but silent anyway.
 * Of a sound shorter than two overlaps, half is blended. */
export function seamless(samples: Float32Array, overlap: number): Float32Array<ArrayBuffer> {
  const blended = Math.min(overlap, Math.floor(samples.length / 2))
  const tail = samples.length - blended
  const loop = samples.slice(0, tail)
  for (let i = 0; i < blended; i++) {
    // Sine and cosine, which keep two unlike pieces of music as loud together as either is alone.
    const turn = ((i / blended) * Math.PI) / 2
    loop[i] = samples[i] * Math.sin(turn) + samples[tail + i] * Math.cos(turn)
  }
  return loop
}
