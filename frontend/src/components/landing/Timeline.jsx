import { useState } from 'react'

import { EVENTS } from './content'
import Reveal from './Reveal'
import SectionHeading from './SectionHeading'

export default function Timeline() {
  const [selected, setSelected] = useState(EVENTS.length - 1)
  const event = EVENTS[selected]

  const onKeyDown = (keyEvent) => {
    if (keyEvent.key === 'ArrowRight')
      setSelected((index) => Math.min(index + 1, EVENTS.length - 1))
    if (keyEvent.key === 'ArrowLeft') setSelected((index) => Math.max(index - 1, 0))
  }

  return (
    <section id="problem" className="section section--tinted" aria-labelledby="problem-title">
      <div className="container">
        <SectionHeading
          id="problem-title"
          eyebrow="Why Cryonix"
          title="The floods come fast, at night, without a warning"
        >
          Glacial lakes in the Hindu Kush and Karakoram are growing as the glaciers melt. When one
          bursts, a wall of water and rock can reach the villages below within minutes to hours.
          These four floods hit our pilot valleys.
        </SectionHeading>

        <Reveal className="timeline">
          <div
            className="timeline__track"
            role="tablist"
            aria-label="Past floods"
            onKeyDown={onKeyDown}
          >
            {EVENTS.map((item, index) => (
              <button
                key={item.date}
                type="button"
                role="tab"
                id={`event-tab-${index}`}
                aria-selected={index === selected}
                aria-controls="event-panel"
                tabIndex={index === selected ? 0 : -1}
                className={`timeline__point ${index === selected ? 'is-active' : ''}`}
                onClick={() => setSelected(index)}
              >
                <span className="timeline__year">{item.year}</span>
                <span className="timeline__place">{item.place}</span>
              </button>
            ))}
          </div>

          <article
            key={event.date}
            id="event-panel"
            role="tabpanel"
            aria-labelledby={`event-tab-${selected}`}
            className="timeline__card"
          >
            <p className="timeline__date">
              {event.date} · {event.place}
            </p>
            <h3 className="timeline__title">{event.title}</h3>
            <p className="timeline__text">{event.text}</p>
            <p className="timeline__sources">
              Sources:{' '}
              {event.sources.map((source, index) => (
                <span key={source.url}>
                  {index > 0 && ', '}
                  <a href={source.url} target="_blank" rel="noreferrer">
                    {source.label}
                  </a>
                </span>
              ))}
            </p>
          </article>
        </Reveal>

        <Reveal as="p" className="timeline__lesson" delay={100}>
          In 2025 one phone call from a shepherd gave Tildas and Rawshan time to leave. Cryonix is
          built so that families do not have to depend on luck: lakes are watched all the time, and
          every household already knows its route.
        </Reveal>
      </div>
    </section>
  )
}
