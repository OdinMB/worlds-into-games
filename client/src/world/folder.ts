// The files of the chosen world's folder as the build finds them. A glob over `@world` names a file by a
// path that is another in the dev server, in a test and in a build; only what stands behind the last
// folder of a name is the same in all three.

/** The addresses in `found`, by each file's path inside the world's `folder`: "crew/musa.webp". */
export function inFolder(found: Readonly<Record<string, string>>, folder: string): Map<string, string> {
  const mark = `/${folder}/`
  return new Map(
    Object.entries(found).map(([path, address]) => [path.slice(path.lastIndexOf(mark) + mark.length), address]),
  )
}
