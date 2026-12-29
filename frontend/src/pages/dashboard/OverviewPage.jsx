import PropTypes from 'prop-types'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { getOverview } from '../../api/dashboard'
import { useAuth } from '../../auth/useAuth'
import LevelBadge from '../../components/dashboard/LevelBadge'
import LevelLegend from '../../components/dashboard/LevelLegend'
import MapPanel from '../../components/dashboard/MapPanel'
import StatCard from '../../components/dashboard/StatCard'
import ValleyPage from '../../components/dashboard/ValleyPage'
import { LakeIcon, PeopleIcon, ShelterIcon, SignalIcon, TriangleIcon } from '../../components/icons'
import { formatNumber, LEVEL_LABELS, whenText } from '../../dashboard/format'
import { useValleyData } from '../../dashboard/hooks'
import { ACTIONS } from '../../dashboard/navigation'

const LAYERS = [
  { key: 'lakes', label: 'Lakes' },
  { key: 'shelters', label: 'Shelters' },
  { key: 'nodes', label: 'LoRa nodes' },
]

function KeyNumbers({ data }) {
  const { lakes, nodes, shelters } = data
  return (
    <div className="kpi-grid">
      <StatCard
        icon={LakeIcon}
        label="Lakes monitored"
        value={lakes.total}
        note={`${lakes.advisory} advisory · ${lakes.watch} watch · ${lakes.warning} warning`}
        to="/lakes"
      />
      <StatCard
        icon={TriangleIcon}
        tone="orange"
        label="Active alerts"
        value={data.active_alerts}
        note={data.active_alerts ? 'Open the alert list' : 'No active alert'}
        to="/alerts"
      />
      <StatCard
        icon={PeopleIcon}
        tone="red"
        label="People at risk"
        value={formatNumber(data.people_at_risk)}
        note="Largest flood scenario of raised lakes"
        to="/exposure"
      />
      <StatCard
        icon={ShelterIcon}
        tone="green"
        label="Shelters open"
        value={`${shelters.open} of ${shelters.total}`}
        note={`${formatNumber(shelters.free)} places free`}
        to="/shelters"
      />
      <StatCard
        icon={SignalIcon}
        label="Nodes online"
        value={`${nodes.online} of ${nodes.total}`}
        note={nodes.silent.length ? `Silent: ${nodes.silent.join(', ')}` : 'All nodes reporting'}
        to="/network"
      />
    </div>
  )
}

KeyNumbers.propTypes = {
  data: PropTypes.shape({
    lakes: PropTypes.objectOf(PropTypes.number).isRequired,
    active_alerts: PropTypes.number.isRequired,
    people_at_risk: PropTypes.number.isRequired,
    shelters: PropTypes.objectOf(PropTypes.number).isRequired,
    nodes: PropTypes.shape({
      total: PropTypes.number.isRequired,
      online: PropTypes.number.isRequired,
      silent: PropTypes.arrayOf(PropTypes.string).isRequired,
    }).isRequired,
  }).isRequired,
}

function NeedsAttention({ rows }) {
  const { user } = useAuth()
  const mayReview = user.permissions.includes(ACTIONS.reviewLakes)
  return (
    <section className="card" aria-labelledby="attention-title">
      <h2 id="attention-title" className="card__title">
        Needs attention
      </h2>
      {rows.length === 0 && (
        <p className="muted">Every lake is at Baseline and nothing waits for review.</p>
      )}
      <ul className="row-list">
        {rows.map((lake) => (
          <li key={lake.code} className="row-list__item">
            <Link to={`/lakes/${lake.code}`} className="row-list__link">
              <span className="row-list__title">
                {lake.code} · {lake.name}
              </span>
              <span className="muted">{lake.reason}</span>
            </Link>
            {lake.waits_for_review && (
              <span className="row-list__review" title={lake.waits_for_review}>
                {mayReview ? <Link to="/review-queue">Review</Link> : 'Waits for review'}
              </span>
            )}
            <LevelBadge level={lake.level} />
          </li>
        ))}
      </ul>
    </section>
  )
}

NeedsAttention.propTypes = {
  rows: PropTypes.arrayOf(
    PropTypes.shape({
      code: PropTypes.string.isRequired,
      name: PropTypes.string.isRequired,
      level: PropTypes.string.isRequired,
      reason: PropTypes.string.isRequired,
      waits_for_review: PropTypes.string,
    }),
  ).isRequired,
}

function LastDelivery({ delivery }) {
  return (
    <section className="card" aria-labelledby="delivery-title">
      <h2 id="delivery-title" className="card__title">
        Last alert delivery
      </h2>
      {delivery ? (
        <>
          <p className="muted">
            <Link to="/alerts">{delivery.code}</Link> · {LEVEL_LABELS[delivery.level]} ·{' '}
            {whenText(delivery.sent_at)} · {delivery.villages} villages
          </p>
          <ul className="bars">
            {delivery.channels.map((channel) => (
              <li key={channel.key}>
                <span className="bars__label">
                  {channel.label}
                  <span className="muted">{channel.percent}% reached</span>
                </span>
                <span
                  className="bars__track"
                  role="meter"
                  aria-label={channel.label}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={channel.percent}
                >
                  <span className="bars__fill" style={{ width: `${channel.percent}%` }} />
                </span>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="muted">No alert has been sent in this valley.</p>
      )}
    </section>
  )
}

LastDelivery.propTypes = {
  delivery: PropTypes.shape({
    code: PropTypes.string.isRequired,
    level: PropTypes.string.isRequired,
    sent_at: PropTypes.string.isRequired,
    villages: PropTypes.number.isRequired,
    channels: PropTypes.arrayOf(
      PropTypes.shape({
        key: PropTypes.string.isRequired,
        label: PropTypes.string.isRequired,
        percent: PropTypes.number.isRequired,
      }),
    ).isRequired,
  }),
}

// DR-01 (FC-92), Figma W03: the whole situation of the chosen valley on one screen.
// Every number opens its detail page.
export default function OverviewPage() {
  const data = useValleyData(getOverview)
  const [layers, setLayers] = useState(['lakes', 'shelters', 'nodes'])

  const toggle = (key) =>
    setLayers((current) =>
      current.includes(key) ? current.filter((item) => item !== key) : [...current, key],
    )

  return (
    <ValleyPage
      title="Overview"
      subtitle="Current status of lakes, shelters and the alert network"
      data={data}
      isEmpty={() => false}
    >
      {(overview) => (
        <>
          <KeyNumbers data={overview} />
          <div className="overview-grid">
            <section className="card" aria-labelledby="map-title">
              <div className="card__header">
                <h2 id="map-title" className="card__title">
                  Valley map
                </h2>
                <div className="chips" role="group" aria-label="Show on map">
                  {LAYERS.map((layer) => (
                    <button
                      key={layer.key}
                      type="button"
                      className={`chip ${layers.includes(layer.key) ? 'chip--active' : ''}`}
                      aria-pressed={layers.includes(layer.key)}
                      onClick={() => toggle(layer.key)}
                    >
                      {layer.label}
                    </button>
                  ))}
                </div>
              </div>
              <MapPanel points={overview.map} layers={layers} legend={<LevelLegend />} />
            </section>
            <div className="overview-side">
              <NeedsAttention rows={overview.needs_attention} />
              <LastDelivery delivery={overview.last_delivery} />
            </div>
          </div>
        </>
      )}
    </ValleyPage>
  )
}
