// Places the labels of the lake markers so that no label covers another marker or label.

const MARKER = 20 // pixels, with its border
const LEFT = 'valley-marker--label-left'
const SHORT = 'valley-marker--label-short'

const overlaps = (a, b) =>
  a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom

const around = ({ x, y }) => ({
  left: x - MARKER / 2,
  right: x + MARKER / 2,
  top: y - MARKER / 2,
  bottom: y + MARKER / 2,
})

function labelBox({ x, y }, label, onTheLeft) {
  const start = x + MARKER / 2
  const box = { top: y - label.offsetHeight / 2, bottom: y + label.offsetHeight / 2 }
  return onTheLeft
    ? { ...box, left: x - MARKER / 2 - label.offsetWidth, right: x - MARKER / 2 }
    : { ...box, left: start, right: start + label.offsetWidth }
}

/**
 * For each marker the first of these that is free: full label right, full label left, ID only
 * right, ID only left. The pointer or the keyboard shows the full label of any marker.
 */
export function placeLabels(map, markers) {
  const width = map.getContainer().clientWidth
  const spots = markers.map((marker) => ({
    element: marker.getElement(),
    label: marker.getElement().querySelector('.valley-marker__label'),
    at: map.project(marker.getLngLat()),
  }))
  const taken = spots.map(({ at }) => around(at))

  spots.forEach(({ element, label, at }, index) => {
    if (!label) return
    const others = taken.filter((_, place) => place !== index)
    const fits = [
      [false, false],
      [false, true],
      [true, false],
      [true, true],
    ].some(([short, left]) => {
      element.classList.toggle(SHORT, short)
      element.classList.toggle(LEFT, left)
      const box = labelBox(at, label, left)
      if (box.left < 0 || box.right > width || others.some((other) => overlaps(box, other))) {
        return false
      }
      taken.push(box)
      return true
    })
    if (!fits) element.classList.remove(LEFT)
  })
}
