// Save a file that came from the API (responseType: 'blob') under the server's file name.

function fileNameFrom(response, fallback) {
  const header = response.headers?.['content-disposition'] ?? ''
  const match = /filename="([^"]+)"/.exec(header)
  return match ? match[1] : fallback
}

export function saveDownload(response, fallbackName) {
  const url = URL.createObjectURL(response.data)
  const link = document.createElement('a')
  link.href = url
  link.download = fileNameFrom(response, fallbackName)
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

/** A failed blob request carries its JSON error inside the blob; read it back. */
export async function readBlobError(error) {
  const blob = error?.response?.data
  if (!(blob instanceof Blob)) return error
  try {
    const parsed = JSON.parse(await blob.text())
    return { ...error, response: { ...error.response, data: parsed } }
  } catch {
    return error
  }
}
