// The book sets the style kit's custom properties (--rot, --wkn, ...) inline on its pieces.
import 'react'

declare module 'react' {
  interface CSSProperties {
    [property: `--${string}`]: string | number | undefined
  }
}
