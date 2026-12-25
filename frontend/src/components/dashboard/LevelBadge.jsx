import PropTypes from 'prop-types'

import { LEVEL_LABELS, LEVEL_TONES } from '../../dashboard/format'
import { AlertIcon, CheckCircleIcon, ClockIcon, EyeIcon, TriangleIcon } from '../icons'

import Badge from './Badge'

const LEVEL_ICONS = {
  baseline: EyeIcon,
  advisory: ClockIcon,
  watch: TriangleIcon,
  warning: AlertIcon,
  all_clear: CheckCircleIcon,
}

// Every level has its own colour, icon and label (LM-04, Figma W04 and W14).
export default function LevelBadge({ level }) {
  return (
    <Badge tone={LEVEL_TONES[level]} icon={LEVEL_ICONS[level]}>
      {LEVEL_LABELS[level]}
    </Badge>
  )
}

LevelBadge.propTypes = {
  level: PropTypes.oneOf(Object.keys(LEVEL_LABELS)).isRequired,
}
