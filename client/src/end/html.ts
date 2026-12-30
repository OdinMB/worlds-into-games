// Text into HTML, escaped unless it is markup already. A page written with `html` can hold any text: one
// put into it can open no element and leave no attribute.

/** A piece of HTML, safe to put into another as it stands. A class with a private field, so that neither a
 * text nor a plain object can pass for one. */
export class Markup {
  readonly #text: string

  constructor(text: string) {
    this.#text = text
  }

  toString(): string {
    return this.#text
  }
}

/** What may be put into a piece; `[]` where there is nothing to put. */
export type Value = string | number | Markup | readonly Value[]

const ESCAPED: Readonly<Record<string, string>> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
}

function written(value: Value): string {
  if (value instanceof Markup) return value.toString()
  if (Array.isArray(value)) return value.map(written).join('')
  return String(value).replace(/[&<>"']/g, (sign) => ESCAPED[sign] ?? sign)
}

/** The tag of a piece of HTML: every value in it is escaped unless it is a piece itself, and a list's are
 * written one after another. An attribute's value has to stand in quotes. */
export function html(strings: TemplateStringsArray, ...values: Value[]): Markup {
  return new Markup(strings.reduce((text, string, i) => text + written(values[i - 1] ?? []) + string))
}

/** `text` as markup, unescaped: for the stylesheet alone, which holds nothing a story brings. */
export function raw(text: string): Markup {
  return new Markup(text)
}
