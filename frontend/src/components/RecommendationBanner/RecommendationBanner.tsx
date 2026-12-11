import type { TripPlan } from '../../types/trip'
import styles from './RecommendationBanner.module.css'

interface RecommendationBannerProps {
  plan: TripPlan
}

export function RecommendationBanner({ plan }: RecommendationBannerProps) {
  const recommended = plan.routes.find((route) => route.id === plan.recommendedRouteId)

  return (
    <section className={styles.banner} aria-label="Recommendation">
      <p className={styles.eyebrow}>Recommended</p>
      <p className={styles.title}>{recommended?.label}</p>
      <p className={styles.reason}>{plan.recommendationReason}</p>
      {plan.advisory && (
        <p className={styles.advisory} role="alert">
          {plan.advisory}
        </p>
      )}
    </section>
  )
}
