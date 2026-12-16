import { useEffect, useRef } from 'react'

import { useReducedMotion } from '../../hooks/useReducedMotion'

// Animated drawing of the idea: a satellite passes over a glacial lake, the flood path runs
// down the valley, and a dashed route leads the village up to a safe assembly point.
export default function HeroScene() {
  const ref = useRef(null)
  const reduced = useReducedMotion()

  useEffect(() => {
    const element = ref.current
    if (!element || reduced) return undefined
    const onMove = (event) => {
      const box = element.getBoundingClientRect()
      const x = (event.clientX - box.left) / box.width - 0.5
      const y = (event.clientY - box.top) / box.height - 0.5
      element.style.setProperty('--px', x.toFixed(3))
      element.style.setProperty('--py', y.toFixed(3))
    }
    window.addEventListener('pointermove', onMove, { passive: true })
    return () => window.removeEventListener('pointermove', onMove)
  }, [reduced])

  return (
    <div className="hero-scene" ref={ref} aria-hidden="true">
      <svg viewBox="0 0 720 520" preserveAspectRatio="xMidYMax slice">
        <defs>
          <linearGradient id="hs-sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#061423" />
            <stop offset="0.6" stopColor="#0c2a44" />
            <stop offset="1" stopColor="#174a6b" />
          </linearGradient>
          <linearGradient id="hs-lake" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#7fd3f7" />
            <stop offset="1" stopColor="#2b8fc7" />
          </linearGradient>
          <linearGradient id="hs-beam" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#7fd3f7" stopOpacity="0.55" />
            <stop offset="1" stopColor="#7fd3f7" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="hs-snow" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#ffffff" />
            <stop offset="1" stopColor="#cfe3f1" />
          </linearGradient>
          <radialGradient id="hs-glow" cx="0.5" cy="0.5" r="0.5">
            <stop offset="0" stopColor="#7fd3f7" stopOpacity="0.5" />
            <stop offset="1" stopColor="#7fd3f7" stopOpacity="0" />
          </radialGradient>
        </defs>

        <rect width="720" height="520" fill="url(#hs-sky)" />
        <g className="hero-scene__stars">
          {[
            [60, 40],
            [140, 90],
            [250, 30],
            [330, 70],
            [420, 25],
            [520, 60],
            [610, 35],
            [680, 95],
            [470, 110],
            [190, 140],
          ].map(([x, y], index) => (
            <circle key={`${x}-${y}`} cx={x} cy={y} r={index % 3 ? 1.2 : 1.8} fill="#cfe8fa" />
          ))}
        </g>

        {/* Satellite on its orbit, with a scanning beam */}
        <g className="hero-scene__orbit">
          <path
            d="M-40 150 Q 360 20 760 140"
            fill="none"
            stroke="#7fd3f7"
            strokeOpacity="0.25"
            strokeDasharray="4 8"
          />
          <g className="hero-scene__satellite">
            <polygon
              points="0,0 70,300 -70,300"
              fill="url(#hs-beam)"
              className="hero-scene__beam"
            />
            <rect x="-9" y="-7" width="18" height="14" rx="2" fill="#e6f3fb" />
            <rect x="-38" y="-4" width="24" height="8" fill="#38a3d6" />
            <rect x="14" y="-4" width="24" height="8" fill="#38a3d6" />
            <circle r="3" cy="9" fill="#7fd3f7" />
          </g>
        </g>

        {/* Far mountains */}
        <g className="hero-scene__layer hero-scene__layer--far">
          <path
            d="M0 300 L90 190 L150 240 L250 120 L340 230 L420 160 L520 250 L610 170 L720 260 V520 H0Z"
            fill="#163a57"
          />
          <path d="M250 120 L222 158 L240 152 L252 166 L268 150 L283 160Z" fill="url(#hs-snow)" />
          <path d="M420 160 L398 190 L414 186 L428 196 L440 184Z" fill="url(#hs-snow)" />
          <path d="M610 170 L590 196 L606 192 L620 202 L632 190Z" fill="url(#hs-snow)" />
        </g>

        {/* Glacier, lake and near mountains */}
        <g className="hero-scene__layer hero-scene__layer--mid">
          <path
            d="M0 360 L130 250 L230 320 L330 230 L450 330 L560 260 L720 350 V520 H0Z"
            fill="#1f5376"
          />
          <path
            d="M300 262 L330 230 L362 262 L350 290 L312 292Z"
            fill="url(#hs-snow)"
            opacity="0.9"
          />
          <ellipse
            cx="336"
            cy="306"
            rx="58"
            ry="13"
            fill="url(#hs-glow)"
            className="hero-scene__glow"
          />
          <ellipse
            cx="336"
            cy="304"
            rx="44"
            ry="9"
            fill="url(#hs-lake)"
            className="hero-scene__lake"
          />
          <path
            d="M336 312 C 330 340, 360 360, 340 392 S 300 440, 330 470 S 380 500, 360 530"
            fill="none"
            stroke="#5bb5e0"
            strokeWidth="5"
            strokeLinecap="round"
            className="hero-scene__river"
          />
        </g>

        {/* Village, safe point and route */}
        <g className="hero-scene__layer hero-scene__layer--near">
          <path
            d="M0 430 L160 380 L260 420 L360 400 L470 440 L600 390 L720 420 V520 H0Z"
            fill="#285f85"
          />
          <path d="M560 392 L600 360 L640 392Z" fill="#2f6d95" />
          {[
            [372, 448],
            [394, 452],
            [384, 470],
            [410, 466],
          ].map(([x, y]) => (
            <g key={`${x}-${y}`} transform={`translate(${x} ${y})`}>
              <rect x="-7" y="-6" width="14" height="10" fill="#e6f3fb" />
              <path d="M-9 -6 L0 -13 L9 -6Z" fill="#cfe3f1" />
              <rect
                x="-2"
                y="-2"
                width="4"
                height="4"
                fill="#f5b942"
                className="hero-scene__window"
              />
            </g>
          ))}
          <path
            d="M415 455 C 460 440, 500 420, 540 410 S 590 380, 600 362"
            fill="none"
            stroke="#f5b942"
            strokeWidth="3"
            strokeDasharray="6 7"
            strokeLinecap="round"
            className="hero-scene__route"
          />
          <g transform="translate(600 360)">
            <line x1="0" y1="0" x2="0" y2="-30" stroke="#e6f3fb" strokeWidth="2" />
            <path d="M0 -30 L20 -24 L0 -18Z" fill="#34d399" className="hero-scene__flag" />
            <circle r="5" fill="#34d399" className="hero-scene__pulse" />
          </g>
        </g>
      </svg>

      <div className="hero-scene__tag hero-scene__tag--lake">
        <span className="dot dot--blue" /> Example: lake area +12% since last pass
      </div>
      <div className="hero-scene__tag hero-scene__tag--route">
        <span className="dot dot--green" /> Example: assembly point, 9 min walk
      </div>
    </div>
  )
}
