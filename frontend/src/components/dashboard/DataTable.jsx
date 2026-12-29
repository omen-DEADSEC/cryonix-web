import PropTypes from 'prop-types'
import { useState } from 'react'

const ARIA_SORT = { 1: 'ascending', '-1': 'descending' }

function compare(first, second) {
  if (first === second) return 0
  if (first == null) return 1
  if (second == null) return -1
  return first < second ? -1 : 1
}

function sortedRows(rows, columns, sort) {
  const column = columns.find((item) => item.key === sort.key)
  if (!column) return rows
  return rows.toSorted((a, b) => sort.direction * compare(column.sortBy(a), column.sortBy(b)))
}

// Heading of a column; a column with `sortBy` gets a button that sorts by it, up or down.
function HeaderCell({ column, sort, onSort }) {
  if (!column.sortBy) return <th scope="col">{column.label}</th>
  const direction = sort.key === column.key ? sort.direction : null
  let arrow = '↕'
  if (direction) arrow = direction === 1 ? '↑' : '↓'
  return (
    <th scope="col" aria-sort={ARIA_SORT[direction]}>
      <button type="button" className="table__sort" onClick={() => onSort(column.key)}>
        {column.label}
        <span aria-hidden="true" className={direction ? undefined : 'table__sort-idle'}>
          {arrow}
        </span>
      </button>
    </th>
  )
}

// Table of the detail pages (W04, W09, W12, W14, W17). Each column renders its own cell.
// With `cards` each row is a card on a phone, so that its buttons are on the screen.
export default function DataTable({ columns, rows, rowKey, caption, cards = false }) {
  const [sort, setSort] = useState({ key: null, direction: 1 })
  const onSort = (key) =>
    setSort((current) => ({ key, direction: current.key === key ? -current.direction : 1 }))

  return (
    <div className={`table-card ${cards ? 'table-card--cards' : ''}`}>
      <table className="table">
        {caption && <caption className="visually-hidden">{caption}</caption>}
        <thead>
          <tr>
            {columns.map((column) => (
              <HeaderCell key={column.key} column={column} sort={sort} onSort={onSort} />
            ))}
          </tr>
        </thead>
        <tbody>
          {sortedRows(rows, columns, sort).map((row) => (
            <tr key={row[rowKey]}>
              {columns.map((column) => (
                <td
                  key={column.key}
                  data-label={column.label}
                  className={column.strong ? 'table__strong' : undefined}
                >
                  {column.render ? column.render(row) : row[column.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const columnShape = PropTypes.shape({
  key: PropTypes.string.isRequired,
  label: PropTypes.string.isRequired,
  render: PropTypes.func,
  sortBy: PropTypes.func,
  strong: PropTypes.bool,
})

HeaderCell.propTypes = {
  column: columnShape.isRequired,
  sort: PropTypes.shape({ key: PropTypes.string, direction: PropTypes.number }).isRequired,
  onSort: PropTypes.func.isRequired,
}

DataTable.propTypes = {
  columns: PropTypes.arrayOf(columnShape).isRequired,
  rows: PropTypes.arrayOf(PropTypes.object).isRequired,
  rowKey: PropTypes.string.isRequired,
  caption: PropTypes.string,
  cards: PropTypes.bool,
}
