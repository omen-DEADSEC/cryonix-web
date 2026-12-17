import PropTypes from 'prop-types'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { readApiError } from '../../api/client'
import { getLake, getNode } from '../../api/dashboard'
import Alert from '../../components/Alert'
import Badge from '../../components/dashboard/Badge'
import PageHeader from '../../components/dashboard/PageHeader'
import { whenText } from '../../dashboard/format'

const LEVEL_TONES = { baseline: 'grey', advisory: 'yellow', watch: 'orange', warning: 'red' }
const title = (text) => text.charAt(0).toUpperCase() + text.slice(1)

function LakeFacts({ lake }) {
  return (
    <dl className="facts">
      <div>
        <dt>Level</dt>
        <dd>
          <Badge tone={LEVEL_TONES[lake.level] ?? 'grey'}>{title(lake.level)}</Badge>
        </dd>
      </div>
      <div>
        <dt>Area</dt>
        <dd>{lake.area_ha} ha</dd>
      </div>
      <div>
        <dt>Against past maximum</dt>
        <dd>
          {lake.area_change_percent > 0 ? `+${lake.area_change_percent}` : lake.area_change_percent}
          %
        </dd>
      </div>
      <div>
        <dt>Hazard rank in valley</dt>
        <dd>{lake.hazard_rank}</dd>
      </div>
      <div>
        <dt>Last satellite pass</dt>
        <dd>{lake.last_pass}</dd>
      </div>
    </dl>
  )
}

LakeFacts.propTypes = {
  lake: PropTypes.shape({
    level: PropTypes.string.isRequired,
    area_ha: PropTypes.number.isRequired,
    area_change_percent: PropTypes.number.isRequired,
    hazard_rank: PropTypes.number.isRequired,
    last_pass: PropTypes.string.isRequired,
  }).isRequired,
}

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

const KINDS = {
  lake: { load: getLake, Facts: LakeFacts, prop: 'lake', what: 'Lake' },
  node: { load: getNode, Facts: NodeFacts, prop: 'node', what: 'Network node' },
}

function ItemDetail({ kind, code }) {
  const [item, setItem] = useState(null)
  const [error, setError] = useState(null)
  const { load, Facts, prop, what } = KINDS[kind]

  useEffect(() => {
    load(code)
      .then(setItem)
      .catch((failure) =>
        setError(
          failure.response?.status === 404
            ? `${what} ${code} was not found.`
            : readApiError(failure).message,
        ),
      )
  }, [code, load, what])

  return (
    <>
      <PageHeader
        title={item ? `${item.code} · ${item.name}` : `${what} ${code}`}
        subtitle={item ? `${item.valley} valley` : undefined}
      />
      <Alert kind="error">{error}</Alert>
      {item && (
        <section className="card">
          {item.is_sample && (
            <p className="sample-note">
              <Badge tone="blue">Sample data</Badge> Sprint 1 shows an invented {what.toLowerCase()}{' '}
              for testing notifications.
            </p>
          )}
          <Facts {...{ [prop]: item }} />
          <Link to="/profile" className="back-link">
            Back to notifications
          </Link>
        </section>
      )}
    </>
  )
}

ItemDetail.propTypes = {
  kind: PropTypes.oneOf(['lake', 'node']).isRequired,
  code: PropTypes.string.isRequired,
}

// The page a notification opens (DR-04). The full lake and node pages come in later sprints.
// The key starts a fresh page for each item, so nothing of the previous one is shown.
export default function ItemDetailPage({ kind }) {
  const { code } = useParams()
  return <ItemDetail key={`${kind}-${code}`} kind={kind} code={code} />
}

ItemDetailPage.propTypes = {
  kind: PropTypes.oneOf(['lake', 'node']).isRequired,
}
