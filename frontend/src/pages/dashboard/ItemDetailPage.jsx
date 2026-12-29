import PropTypes from 'prop-types'
import { Link, useParams } from 'react-router-dom'

import { getNode } from '../../api/dashboard'
import Alert from '../../components/Alert'
import Badge from '../../components/dashboard/Badge'
import PageHeader from '../../components/dashboard/PageHeader'
import { whenText } from '../../dashboard/format'
import { useItem, useValleyOf } from '../../dashboard/hooks'

const title = (text) => text.charAt(0).toUpperCase() + text.slice(1)

function NodeFacts({ node }) {
  return (
    <dl className="facts">
      <div>
        <dt>Status</dt>
        <dd>
          <Badge tone={node.is_silent ? 'red' : 'green'}>
            {node.is_silent ? 'Silent' : 'Reporting'}
          </Badge>
        </dd>
      </div>
      <div>
        <dt>Type</dt>
        <dd>{title(node.kind)}</dd>
      </div>
      <div>
        <dt>Battery</dt>
        <dd>{node.battery_percent}%</dd>
      </div>
      <div>
        <dt>Uptime</dt>
        <dd>{node.uptime_percent}%</dd>
      </div>
      <div>
        <dt>Last report</dt>
        <dd>{whenText(node.last_report)}</dd>
      </div>
      <div>
        <dt>Silent periods</dt>
        <dd>{node.silent_periods.length}</dd>
      </div>
    </dl>
  )
}

NodeFacts.propTypes = {
  node: PropTypes.shape({
    is_silent: PropTypes.bool.isRequired,
    kind: PropTypes.string.isRequired,
    battery_percent: PropTypes.number.isRequired,
    uptime_percent: PropTypes.number.isRequired,
    last_report: PropTypes.string.isRequired,
    silent_periods: PropTypes.arrayOf(PropTypes.object).isRequired,
  }).isRequired,
}

function NodeDetail({ code }) {
  const { item: node, error } = useItem(getNode, code, 'Network node')
  useValleyOf(node)

  return (
    <>
      <PageHeader
        title={node ? `${node.code} · ${node.name}` : `Network node ${code}`}
        subtitle={node ? `${node.valley} valley` : undefined}
      />
      <Alert kind="error">{error}</Alert>
      {node && (
        <section className="card">
          {node.is_sample && (
            <p className="sample-note">
              <Badge tone="blue">Sample data</Badge> An invented network node for testing
              notifications.
            </p>
          )}
          <NodeFacts node={node} />
          <Link to="/profile" className="back-link">
            Back to notifications
          </Link>
        </section>
      )}
    </>
  )
}

NodeDetail.propTypes = { code: PropTypes.string.isRequired }

// The page a node notification opens (DR-04); lakes have their own page (LakePage). The full
// node page comes in a later sprint. The key starts a fresh page for each node.
export default function ItemDetailPage() {
  const { code } = useParams()
  return <NodeDetail key={code} code={code} />
}
