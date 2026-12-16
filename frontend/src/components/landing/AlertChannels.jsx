import { useState } from 'react'

import { CHANNELS } from './content'
import Reveal from './Reveal'
import SectionHeading from './SectionHeading'

const ICONS = {
  mobile: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <rect x="7" y="2" width="10" height="20" rx="2" />
      <path d="M11 18h2" />
    </svg>
  ),
  radio: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 12v10M8 22h8" />
      <circle cx="12" cy="10" r="2" />
      <path d="M7.8 5.8a6 6 0 0 0 0 8.4M16.2 5.8a6 6 0 0 1 0 8.4M5 3a10 10 0 0 0 0 14M19 3a10 10 0 0 1 0 14" />
    </svg>
  ),
  people: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="9" cy="7" r="3" />
      <path d="M3 21v-1a6 6 0 0 1 12 0v1" />
      <circle cx="17" cy="9" r="2.5" />
      <path d="M15.5 14.2A5 5 0 0 1 21 19v2" />
    </svg>
  ),
}

export default function AlertChannels() {
  const [networkUp, setNetworkUp] = useState(true)
  const reached = CHANNELS.filter((channel) => networkUp || !channel.needsNetwork).length

  return (
    <section id="alerts" className="section" aria-labelledby="alerts-title">
      <div className="container">
        <SectionHeading
          id="alerts-title"
          eyebrow="Alerts"
          title="Three channels, so the warning always gets through"
        >
          During floods the mobile network often fails: Chitral’s internet was cut during the August
          2026 floods. Cryonix never depends on one channel. Switch the network off to see what
          still reaches the village.
        </SectionHeading>

        <Reveal className="channels">
          <div className="channels__switch">
            <button
              type="button"
              role="switch"
              aria-checked={networkUp}
              className={`network-switch ${networkUp ? 'is-on' : ''}`}
              onClick={() => setNetworkUp((value) => !value)}
            >
              <span className="network-switch__track">
                <span className="network-switch__thumb" />
              </span>
              Mobile network {networkUp ? 'working' : 'down'}
            </button>
            <p className="channels__result" aria-live="polite">
              {reached} of {CHANNELS.length} channels reach the village
            </p>
          </div>

          <ul className="channels__grid">
            {CHANNELS.map((channel) => {
              const works = networkUp || !channel.needsNetwork
              return (
                <li key={channel.key} className={`channel ${works ? 'is-working' : 'is-down'}`}>
                  <span className="channel__icon">{ICONS[channel.key]}</span>
                  <h3 className="channel__title">{channel.title}</h3>
                  <p>{channel.text}</p>
                  <p className="channel__status">{works ? 'Delivering' : 'No signal'}</p>
                </li>
              )
            })}
          </ul>
        </Reveal>
      </div>
    </section>
  )
}
