/** Numbers from 0 to 1, always the same ones for a seed (a Park-Miller generator, the style kit's
 * `R(seed)`), for shapes that look torn by hand and are the same on every load. */
export function random(seed: number): () => number {
  let s = seed
  return () => {
    s = (s * 16807) % 2147483647
    return (s - 1) / 2147483646
  }
}
