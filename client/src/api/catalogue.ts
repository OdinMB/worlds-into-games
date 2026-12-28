// The catalogue the client ships with: the crew, items, stances, rites and customs and their words,
// so the crew pick draws before the server answers (ADR-0049). catalogue.json is written from the
// server's content by scripts/write_catalogue.py, never by hand; a server test holds it to the
// content, and the type here holds its shape to types.ts.

import json from './catalogue.json'
import type { Catalogue } from './types'

export const catalogue: Catalogue = json
