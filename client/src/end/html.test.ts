import { describe, expect, it } from 'vitest'

import { html, raw } from './html'

describe('html', () => {
  it('escapes a text put into it', () => {
    expect(String(html`<p>${`<b> & "you" & 'me'`}</p>`)).toBe(
      '<p>&lt;b&gt; &amp; &quot;you&quot; &amp; &#39;me&#39;</p>',
    )
  })

  it('lets no text out of the attribute it stands in', () => {
    expect(String(html`<a href="${'"><i title=\''}">x</a>`)).toBe(
      '<a href="&quot;&gt;&lt;i title=&#39;">x</a>',
    )
  })

  it('escapes a piece inside a piece once', () => {
    const inner = html`<b>${'bread & butter'}</b>`
    expect(String(html`<p>${html`<i>${inner}</i>`}</p>`)).toBe('<p><i><b>bread &amp; butter</b></i></p>')
  })

  it('joins a list with nothing between, a list in a list too, and escapes the texts in it', () => {
    const list = [html`<li>1</li>`, [html`<li>2</li>`, '<'], 3]
    expect(String(html`<ul>${list}${[]}</ul>`)).toBe('<ul><li>1</li><li>2</li>&lt;3</ul>')
  })

  it('writes what raw is given as it stands', () => {
    expect(String(html`<style>${raw('a > b{ content:"&"; }')}</style>`)).toBe(
      '<style>a > b{ content:"&"; }</style>',
    )
  })

  it('takes no look-alike of a piece for one', () => {
    const lookAlike = { toString: () => '<b>' } as unknown as string
    expect(String(html`${lookAlike}`)).toBe('&lt;b&gt;')
  })
})
