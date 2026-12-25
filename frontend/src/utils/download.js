// Save a file that came from the API (responseType: 'blob') under the server's file name.

function fileNameFrom(response, fallback) {
  const header = response.headers?.['content-disposition'] ?? ''
  const match = /filename="([^"]+)"/.exec(header)
  return match ? match[1] : fallback
}

function saveBlob(blob, fileName) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export function saveDownload(response, fallbackName) {
  saveBlob(response.data, fileNameFrom(response, fallbackName))
}

// A text that starts like a formula gets an apostrophe, so Excel shows it and does not run it.
// Changes such as "+10.2% vs maximum" are safe: only letters, digits and spaces follow the %.
const FORMULA_START = /^[=+\-@\t\r]/
const PLAIN_CHANGE = /^[+-][\d.]+%[a-z0-9 ]*$/i

function csvCell(value) {
  const text = String(value ?? '')
  const safe = FORMULA_START.test(text) && !PLAIN_CHANGE.test(text) ? `'${text}` : text
  return `"${safe.replaceAll('"', '""')}"`
}

/** Saves a table shown on the page as CSV. `columns` are [heading, (row) => value] pairs. */
export function saveCsv(fileName, columns, rows) {
  const lines = [
    columns.map(([heading]) => csvCell(heading)),
    ...rows.map((row) => columns.map(([, value]) => csvCell(value(row)))),
  ]
  // The mark at the start makes Excel read the file as UTF-8
  const text = `\uFEFF${lines.map((line) => line.join(',')).join('\r\n')}`
  saveBlob(new Blob([text], { type: 'text/csv;charset=utf-8' }), fileName)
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
