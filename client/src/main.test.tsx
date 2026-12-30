// @vitest-environment jsdom
// The page as the browser starts it, on a run that no spread can draw.
import { act, fireEvent, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'

// Loaded ahead of the test, whose time main.tsx would otherwise spend on loading the whole book.
import './App'
import { keepRun, ownRun } from './api/ownRun'
import { member, runView } from './testing/fixtures'
import { jsonAnswer } from './testing/server'

it('shows a page to go on from, and not a blank one, where the remembered run cannot be drawn', async () => {
  // React says on the console what it caught, and jsdom that it reloads no page.
  vi.spyOn(console, 'error').mockImplementation(() => {})
  const run = runView([member('halima')])
  vi.stubGlobal('fetch', async (path: string) =>
    jsonAnswer(path === '/api/health' ? { status: 'ok' } : { ...run, next: {} }),
  )
  vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
  keepRun(run.id)
  document.body.innerHTML = '<div id="root"></div>'
  await act(() => import('./main'))
  await screen.findByRole('alert', {}, { timeout: 5000 })
  expect(ownRun()).toBe(run.id)
  fireEvent.click(screen.getByRole('button', { name: 'Leave this run and begin a new one' }))
  expect(ownRun()).toBeNull()
}, 20_000)
