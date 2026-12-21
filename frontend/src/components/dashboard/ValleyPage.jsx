import PropTypes from 'prop-types'

import Alert from '../Alert'
import EmptyState from './EmptyState'
import PageHeader from './PageHeader'

// Frame of a page that shows data of the valley chosen in the top bar: header, error,
// "loading" and "nothing here" states; `children(results)` draws the page.
const isEmptyList = (results) => Array.isArray(results) && results.length === 0

export default function ValleyPage({
  title,
  subtitle,
  actions,
  data,
  isEmpty = isEmptyList,
  children,
}) {
  const { valley, results, error } = data
  let body = null
  if (error) body = <Alert kind="error">{error}</Alert>
  else if (!valley) body = <EmptyState title="No valley" text="Your account sees no valley yet." />
  else if (results === null) body = <p className="muted">Loading…</p>
  else if (isEmpty(results))
    body = (
      <div className="card">
        <EmptyState title="Nothing here yet" text={`No data for ${valley.name} yet.`} />
      </div>
    )
  else body = children(results)

  return (
    <>
      <PageHeader title={title} subtitle={subtitle} actions={actions} />
      {body}
    </>
  )
}

ValleyPage.propTypes = {
  title: PropTypes.string.isRequired,
  subtitle: PropTypes.string.isRequired,
  actions: PropTypes.node,
  data: PropTypes.shape({
    valley: PropTypes.object,
    results: PropTypes.oneOfType([PropTypes.array, PropTypes.object]),
    error: PropTypes.string,
  }).isRequired,
  isEmpty: PropTypes.func,
  children: PropTypes.func.isRequired,
}
