// The server's state for React, apart from awake.ts so that the overview page, which wakes the server
// too, loads no React (ADR-0056).

import { useSyncExternalStore } from 'react'

import { serverNow, subscribeServer, type Server } from './awake'

/** The server as this page sees it, the component drawing again whenever that changes. */
export function useServer(): Server {
  return useSyncExternalStore(subscribeServer, serverNow)
}
