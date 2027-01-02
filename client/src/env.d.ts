// What a build says of itself (vite.config.ts, from world/site.ts), beside what Vite puts there.

interface ImportMetaEnv {
  /** The public host of the owner's site (PUBLIC_HOST in world/site.ts); empty for a game alone. */
  readonly PUBLIC_HOST: string
  /** 'yes' where the game belongs to the owner's site: it then links the legal pages and counts visits.
   * Empty for a game alone. */
  readonly WITH_SITE: 'yes' | ''
  /** The folder's name of the world this build holds. */
  readonly WORLD: string
}
