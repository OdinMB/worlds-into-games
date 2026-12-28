// Puts the postal address and the email address into the legal pages, which carry them encoded:
// `data-c` is text, `data-m` an email address its link writes to.

import { plain } from './plain'

for (const place of document.querySelectorAll<HTMLElement>('[data-c]')) {
  place.textContent = plain(place.dataset.c!)
}

for (const link of document.querySelectorAll<HTMLAnchorElement>('[data-m]')) {
  const address = plain(link.dataset.m!)
  link.textContent = address
  link.href = `mailto:${address}`
}
