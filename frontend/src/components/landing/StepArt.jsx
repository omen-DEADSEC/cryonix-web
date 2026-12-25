import PropTypes from 'prop-types'

// Small drawings for the five steps of "How it works".
const frame = { viewBox: '0 0 320 200', role: 'img' }
// Grid lines of the satellite tile in the first drawing, every 40 px
const GRID_X = [0, 40, 80, 120, 160, 200, 240, 280]
const GRID_Y = [0, 40, 80, 120, 160]

function Watch() {
  return (
    <svg {...frame} aria-label="Satellite image with a lake outline drawn by the model">
      <rect width="320" height="200" rx="12" fill="#0c2a44" />
      {GRID_X.map((x) => (
        <line key={`v${x}`} x1={x} y1="0" x2={x} y2="200" stroke="#174a6b" />
      ))}
      {GRID_Y.map((y) => (
        <line key={`h${y}`} x1="0" y1={y} x2="320" y2={y} stroke="#174a6b" />
      ))}
      <path
        d="M110 90 C 120 60, 200 55, 215 85 S 200 140, 160 138 S 100 120, 110 90Z"
        fill="#2b8fc7"
        opacity="0.8"
      />
      <path
        className="art-draw"
        d="M104 90 C 112 52, 208 48, 224 85 S 206 148, 160 146 S 94 122, 104 90Z"
        fill="none"
        stroke="#7fd3f7"
        strokeWidth="3"
        strokeDasharray="6 5"
      />
      <rect x="196" y="20" width="108" height="30" rx="8" fill="#061423" opacity="0.85" />
      <text x="208" y="40" fill="#7fd3f7" fontSize="13" fontFamily="Inter, sans-serif">
        Lake outline
      </text>
    </svg>
  )
}

function Flood() {
  return (
    <svg {...frame} aria-label="Flood path running down a valley with arrival times">
      <rect width="320" height="200" rx="12" fill="#0c2a44" />
      <path d="M0 40 L80 10 L150 50 L240 15 L320 45 V0 H0Z" fill="#163a57" />
      <ellipse cx="70" cy="40" rx="26" ry="8" fill="#2b8fc7" />
      <path
        className="art-flow"
        d="M80 46 C 120 70, 110 100, 160 115 S 240 140, 300 190"
        fill="none"
        stroke="#38a3d6"
        strokeWidth="18"
        strokeLinecap="round"
        opacity="0.55"
      />
      {[
        [150, 112, '12 min'],
        [230, 146, '25 min'],
      ].map(([x, y, label]) => (
        <g key={label} transform={`translate(${x} ${y})`}>
          <circle r="5" fill="#f5b942" />
          <rect x="10" y="-12" width="58" height="22" rx="6" fill="#061423" opacity="0.85" />
          <text x="18" y="4" fill="#f5b942" fontSize="12" fontFamily="Inter, sans-serif">
            {label}
          </text>
        </g>
      ))}
    </svg>
  )
}

function Exposure() {
  const homes = [
    [60, 120, false],
    [90, 140, true],
    [120, 115, true],
    [150, 150, true],
    [200, 120, false],
    [230, 150, true],
    [265, 110, false],
    [180, 165, true],
  ]
  return (
    <svg {...frame} aria-label="Homes inside the flood path marked as at risk">
      <rect width="320" height="200" rx="12" fill="#0c2a44" />
      <path
        d="M40 200 C 90 150, 130 130, 160 140 S 230 150, 280 200Z"
        fill="#38a3d6"
        opacity="0.25"
      />
      {homes.map(([x, y, risk]) => (
        <g
          key={`${x}-${y}`}
          transform={`translate(${x} ${y})`}
          className={risk ? 'art-blink' : undefined}
        >
          <rect x="-9" y="-7" width="18" height="13" fill={risk ? '#f87171' : '#e6f3fb'} />
          <path d="M-11 -7 L0 -16 L11 -7Z" fill={risk ? '#fca5a5' : '#cfe3f1'} />
        </g>
      ))}
      <rect x="18" y="18" width="150" height="30" rx="8" fill="#061423" opacity="0.85" />
      <circle cx="34" cy="33" r="5" fill="#f87171" />
      <text x="46" y="38" fill="#fca5a5" fontSize="13" fontFamily="Inter, sans-serif">
        5 homes at risk
      </text>
    </svg>
  )
}

function Routes() {
  return (
    <svg {...frame} aria-label="Walking routes from homes to an assembly point on high ground">
      <rect width="320" height="200" rx="12" fill="#0c2a44" />
      <path d="M200 200 L260 70 L320 120 V200Z" fill="#1f5376" />
      <path d="M0 200 C 60 160, 120 170, 160 200Z" fill="#38a3d6" opacity="0.3" />
      <path
        className="art-route"
        d="M70 170 C 120 150, 180 130, 250 80"
        fill="none"
        stroke="#f5b942"
        strokeWidth="3"
        strokeDasharray="7 6"
      />
      <path
        className="art-route"
        d="M120 185 C 170 170, 220 150, 250 80"
        fill="none"
        stroke="#f5b942"
        strokeWidth="3"
        strokeDasharray="7 6"
        opacity="0.6"
      />
      <g transform="translate(250 78)">
        <circle r="14" fill="#34d399" opacity="0.25" className="art-pulse" />
        <circle r="7" fill="#34d399" />
      </g>
      <rect x="180" y="20" width="124" height="30" rx="8" fill="#061423" opacity="0.85" />
      <text x="192" y="40" fill="#34d399" fontSize="13" fontFamily="Inter, sans-serif">
        Assembly point
      </text>
    </svg>
  )
}

function Alert() {
  return (
    <svg {...frame} aria-label="An approved alert going out by phone, village radio and app">
      <rect width="320" height="200" rx="12" fill="#0c2a44" />
      <g transform="translate(160 100)">
        {[30, 55, 80].map((r, i) => (
          <circle
            key={r}
            r={r}
            fill="none"
            stroke="#f5b942"
            strokeOpacity={0.5 - i * 0.12}
            className="art-wave"
            style={{ animationDelay: `${i * 0.4}s` }}
          />
        ))}
        <rect x="-36" y="-22" width="72" height="44" rx="10" fill="#f5b942" />
        <text
          x="0"
          y="6"
          textAnchor="middle"
          fill="#061423"
          fontSize="14"
          fontWeight="700"
          fontFamily="Inter, sans-serif"
        >
          EVACUATE
        </text>
      </g>
      {[
        [40, 40, 'Phones'],
        [228, 40, 'Village radio'],
        [118, 178, 'Cryonix app'],
      ].map(([x, y, label]) => (
        <text key={label} x={x} y={y} fill="#cfe8fa" fontSize="13" fontFamily="Inter, sans-serif">
          {label}
        </text>
      ))}
    </svg>
  )
}

const ART = { watch: Watch, flood: Flood, exposure: Exposure, routes: Routes, alert: Alert }

export default function StepArt({ step }) {
  const Art = ART[step]
  return <Art />
}

StepArt.propTypes = {
  step: PropTypes.oneOf(Object.keys(ART)).isRequired,
}
