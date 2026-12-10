import type { RouteOption } from '../../types/trip'
import { RouteCard } from '../RouteCard'
import styles from './RouteList.module.css'

interface RouteListProps {
  routes: RouteOption[]
  selectedRouteId: string | null
  onSelect: (routeId: string) => void
}

export function RouteList({ routes, selectedRouteId, onSelect }: RouteListProps) {
  const ranked = [...routes].sort((a, b) => a.rank - b.rank)

  return (
    <ol className={styles.list} aria-label="Route options, safest first">
      {ranked.map((route) => (
        <li key={route.id}>
          <RouteCard route={route} isSelected={route.id === selectedRouteId} onSelect={onSelect} />
        </li>
      ))}
    </ol>
  )
}
