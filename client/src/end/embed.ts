// Files of the game as `data:` addresses, for a page that carries all it shows (end/keepStory.ts): a file
// as it is, or a picture made small. Whatever does not arrive whole is an error, never an empty address.

function readData(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(reader.error ?? new Error('the file could not be read'))
    reader.readAsDataURL(blob)
  })
}

/** The file at `url`, as it is. */
export async function fileData(url: string): Promise<string> {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`${url}: ${response.status}`)
  return readData(await response.blob())
}

/** The width or the height a picture is brought down to, the other following. */
export type PictureSize = { width: number } | { height: number }

/** How large to draw `image`: at `size`, but never larger than it is. */
function fitted({ naturalWidth, naturalHeight }: HTMLImageElement, size: PictureSize): [number, number] {
  const wanted = 'width' in size ? size.width / naturalWidth : size.height / naturalHeight
  const scale = Math.min(1, wanted)
  return [Math.round(naturalWidth * scale), Math.round(naturalHeight * scale)]
}

/** Trims the soft halo baked around a cut-out, as the book's #cut filter does (book/Book.tsx): the same
 * slope and intercept, on an alpha from 0 to 255, which the array itself keeps within. */
function trimHalo({ data }: ImageData): void {
  for (let alpha = 3; alpha < data.length; alpha += 4) data[alpha] = data[alpha] * 3.5 - 2.3 * 255
}

const JPEG = 'image/jpeg'
const QUALITY = 0.8

/** The picture at `url`, no larger than `size`, cut out as in the book and laid on the colour `ground`,
 * since a JPEG has nothing to see through. */
export async function pictureData(url: string, size: PictureSize, ground: string): Promise<string> {
  const image = new Image()
  image.src = url
  await image.decode()

  const canvas = document.createElement('canvas')
  const [width, height] = fitted(image, size)
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext('2d')
  if (context === null) throw new Error('this browser draws on no canvas')

  context.imageSmoothingQuality = 'high'
  context.drawImage(image, 0, 0, width, height)
  const pixels = context.getImageData(0, 0, width, height)
  trimHalo(pixels)
  context.putImageData(pixels, 0, 0)

  context.globalCompositeOperation = 'destination-over'
  context.fillStyle = ground
  context.fillRect(0, 0, width, height)

  const data = canvas.toDataURL(JPEG, QUALITY)
  if (!data.startsWith(`data:${JPEG}`)) throw new Error(`${url} could not be written as a JPEG`)
  return data
}
