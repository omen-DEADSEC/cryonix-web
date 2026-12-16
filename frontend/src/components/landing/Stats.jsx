import { useEffect, useState } from 'react'
import PropTypes from 'prop-types'

import { useInView } from '../../hooks/useInView'
import { useReducedMotion } from '../../hooks/useReducedMotion'
import { STATS } from './content'

function CountUp({ to, run }) {
  const reduced = useReducedMotion()
  const [value, setValue] = useState(reduced ? to : 0)

  useEffect(() => {
    if (!run || reduced) return undefined
    let frame
    const start = performance.now()
    const tick = (now) => {
      const progress = Math.min((now - start) / 1200, 1)
      setValue(Math.round(to * (1 - (1 - progress) ** 3)))
      if (progress < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [run, reduced, to])

  return <span className="stat__value">{reduced ? to : value}</span>
}

export default function Stats() {
  const [ref, inView] = useInView({ threshold: 0.4 })
  return (
    <section id="stats" className="stats" aria-label="Cryonix in numbers" ref={ref}>
      <ul className="stats__list">
        {STATS.map((stat) => (
          <li key={stat.label} className="stat">
            <CountUp to={stat.value} run={inView} />
            <span className="stat__label">{stat.label}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}

CountUp.propTypes = {
  to: PropTypes.number.isRequired,
  run: PropTypes.bool.isRequired,
}
