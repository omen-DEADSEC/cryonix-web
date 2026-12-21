import { Link } from 'react-router-dom'

import { getNodes } from '../../api/dashboard'
import Badge from '../../components/dashboard/Badge'
import DataTable from '../../components/dashboard/DataTable'
import MapPanel from '../../components/dashboard/MapPanel'
import StatCard from '../../components/dashboard/StatCard'
import ValleyPage from '../../components/dashboard/ValleyPage'
import { AlertIcon, BellIcon, SignalIcon } from '../../components/icons'
import { whenText } from '../../dashboard/format'
import { useValleyData } from '../../dashboard/hooks'

const LOW_BATTERY = 30 // percent

function nodeState(node) {
  if (node.is_silent) return <Badge tone="red">Silent</Badge>
  if (node.battery_percent < LOW_BATTERY) return <Badge tone="yellow">Low battery</Badge>
  return <Badge tone="green">Online</Badge>
}

const COLUMNS = [
  {
    key: 'code',
    label: 'Node',
    strong: true,
    render: (node) => (
      <Link to={`/network/${node.code}`}>
        {node.code} · {node.name}
      </Link>
    ),
  },
  { key: 'kind', label: 'Kind', render: (node) => node.kind[0].toUpperCase() + node.kind.slice(1) },
  { key: 'battery', label: 'Battery', render: (node) => `${node.battery_percent}%` },
  { key: 'uptime', label: 'Uptime', render: (node) => `${node.uptime_percent}%` },
  { key: 'last_report', label: 'Last contact', render: (node) => whenText(node.last_report) },
  { key: 'status', label: 'Status', render: nodeState },
]

// Figma W17: LoRa gateways, relays and village nodes of the valley (opened from DR-01).
export default function NetworkPage() {
  const data = useValleyData(getNodes)

  return (
    <ValleyPage
      title="Network health"
      subtitle="LoRa gateway, relays and loudspeaker nodes"
      data={data}
    >
      {(nodes) => {
        const silent = nodes.filter((node) => node.is_silent)
        const weakest = nodes.reduce((low, node) =>
          node.battery_percent < low.battery_percent ? node : low,
        )
        return (
          <>
            <div className="kpi-grid">
              <StatCard icon={SignalIcon} label="Nodes" value={nodes.length} />
              <StatCard
                icon={SignalIcon}
                tone="green"
                label="Online"
                value={nodes.length - silent.length}
              />
              <StatCard
                icon={BellIcon}
                tone="red"
                label="Silent"
                value={silent.length}
                note={silent.map((node) => node.code).join(', ') || 'None'}
              />
              <StatCard
                icon={AlertIcon}
                tone="yellow"
                label="Lowest battery"
                value={`${weakest.battery_percent}%`}
                note={`${weakest.code} ${weakest.name}`}
              />
            </div>
            <section className="card section-gap-bottom" aria-labelledby="network-map-title">
              <h2 id="network-map-title" className="card__title">
                Network map
              </h2>
              <MapPanel
                points={{ nodes: nodes.map((node) => ({ ...node, online: !node.is_silent })) }}
                layers={['nodes']}
                legend={
                  <ul className="map-legend" aria-label="Node state">
                    <li>
                      <span className="map-legend__dot valley-marker--node" />
                      Online
                    </li>
                    <li>
                      <span className="map-legend__dot valley-marker--silent" />
                      Silent
                    </li>
                  </ul>
                }
              />
            </section>
            <DataTable columns={COLUMNS} rows={nodes} rowKey="code" caption="Network nodes" />
          </>
        )
      }}
    </ValleyPage>
  )
}
