import { useValley } from '../../dashboard/hooks'
import { PinIcon } from '../icons'

// "Ghizer · ..." picker in the top bar. Lists the active (pilot) valleys.
export default function ValleyPicker() {
  const { active, valley, chooseValley } = useValley()

  if (!valley) return null
  return (
    <label className="valley-picker">
      <PinIcon />
      <span className="visually-hidden">Valley</span>
      <select value={valley.id} onChange={(event) => chooseValley(Number(event.target.value))}>
        {active.map((item) => (
          <option key={item.id} value={item.id}>
            {item.name} · {item.district}
          </option>
        ))}
      </select>
    </label>
  )
}
