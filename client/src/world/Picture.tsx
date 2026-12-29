// A thing's picture: the world's file where it has one, else a cut-paper drawing of what kind of thing it
// is (ADR-0061). Whoever shows one never has to ask which.

import type { CSSProperties } from 'react'

import { fileOf, type PictureRef } from './pictures'
import { StandIn } from './standIns'

export interface PictureProps {
  of: PictureRef
  /** What it says to a screen reader, or empty where the words beside it say the same. */
  alt?: string
  className?: string
  style?: CSSProperties
}

export function Picture({ of, alt = '', className, style }: PictureProps) {
  const file = fileOf(of)
  if (file === undefined) return <StandIn of={of} alt={alt} className={className} style={style} />
  return <img className={className} style={style} src={file} alt={alt} draggable={false} />
}
