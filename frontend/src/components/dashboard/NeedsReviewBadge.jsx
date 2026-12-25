import { EyeIcon } from '../icons'

import Badge from './Badge'

/** LM-09: the models agree on less than 70% of this outline. */
export default function NeedsReviewBadge() {
  return (
    <Badge tone="orange" icon={EyeIcon}>
      Needs review
    </Badge>
  )
}
