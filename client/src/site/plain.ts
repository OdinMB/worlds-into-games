// The postal address and the email address stand encoded in the legal pages, so that harvesters
// reading the source find neither. That keeps out the simple ones; it hides nothing.

/** What `encoded`, its base64 text turned back to front, says. */
export function plain(encoded: string): string {
  return atob([...encoded].reverse().join(''))
}
