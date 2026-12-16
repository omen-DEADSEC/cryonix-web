import { useEffect, useState } from 'react'

import { useInView } from '../../hooks/useInView'
import { useReducedMotion } from '../../hooks/useReducedMotion'
import { STEPS } from './content'
import SectionHeading from './SectionHeading'
import StepArt from './StepArt'

const STEP_MS = 6000

export default function HowItWorks() {
  const [current, setCurrent] = useState(0)
  const [paused, setPaused] = useState(false)
  const reduced = useReducedMotion()
  const [ref, inView] = useInView({ threshold: 0.3 })
  const playing = inView && !paused && !reduced
  const step = STEPS[current]

  useEffect(() => {
    if (!playing) return undefined
    const timer = setTimeout(() => setCurrent((index) => (index + 1) % STEPS.length), STEP_MS)
    return () => clearTimeout(timer)
  }, [playing, current])

  const choose = (index) => {
    setCurrent(index)
    setPaused(true)
  }

  return (
    <section id="how" className="section" aria-labelledby="how-title" ref={ref}>
      <div className="container">
        <SectionHeading
          id="how-title"
          eyebrow="How it works"
          title="Five steps from a satellite image to a household alert"
        >
          Each step feeds the next, so an officer sees not only that a lake is growing, but who is
          in danger, how much time they have and where they should go.
        </SectionHeading>

        <div className="steps">
          <div className="steps__tabs" role="tablist" aria-label="Steps">
            {STEPS.map((item, index) => (
              <button
                key={item.key}
                type="button"
                role="tab"
                id={`step-tab-${item.key}`}
                aria-selected={index === current}
                aria-controls="step-panel"
                className={`steps__tab ${index === current ? 'is-active' : ''} ${index < current ? 'is-done' : ''}`}
                onClick={() => choose(index)}
              >
                <span className="steps__number">{index + 1}</span>
                <span className="steps__label">
                  <span className="steps__module">{item.module}</span>
                  {item.short}
                </span>
                {index === current && playing && (
                  <span className="steps__progress" style={{ animationDuration: `${STEP_MS}ms` }} />
                )}
              </button>
            ))}
          </div>

          <div
            key={step.key}
            id="step-panel"
            role="tabpanel"
            aria-labelledby={`step-tab-${step.key}`}
            className="steps__panel"
          >
            <div className="steps__art">
              <StepArt step={step.key} />
              <p className="steps__caption">Illustration, not real data</p>
            </div>
            <div className="steps__body">
              <p className="eyebrow">
                Step {current + 1} · {step.module}
              </p>
              <h3 className="steps__title">{step.title}</h3>
              <p>{step.text}</p>
              <ul className="check-list">
                {step.points.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
              <button
                type="button"
                className="steps__toggle"
                onClick={() => setPaused((value) => !value)}
              >
                {paused || reduced ? 'Play the steps' : 'Pause'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
