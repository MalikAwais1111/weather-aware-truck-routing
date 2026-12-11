import { useState, type FormEvent } from 'react'

import { DEFAULT_LOAD_WEIGHT_LBS, SAMPLE_INTERVALS } from '../../constants/config'
import type { Place } from '../../types/place'
import type { SampleInterval, TripPlanRequest } from '../../types/trip'
import { fromDateTimeLocalValue, nextQuarterHour, toDateTimeLocalValue } from '../../utils/datetime'
import { LocationSearchInput } from '../LocationSearchInput'
import styles from './TripForm.module.css'

interface TripFormProps {
  onSubmit: (request: TripPlanRequest) => void
  isSubmitting: boolean
}

export function TripForm({ onSubmit, isSubmitting }: TripFormProps) {
  const [origin, setOrigin] = useState<Place | null>(null)
  const [destination, setDestination] = useState<Place | null>(null)
  const [departure, setDeparture] = useState(() => toDateTimeLocalValue(nextQuarterHour()))
  const [loadWeight, setLoadWeight] = useState(String(DEFAULT_LOAD_WEIGHT_LBS))
  const [sampleInterval, setSampleInterval] = useState<SampleInterval>(25)

  const loadWeightLbs = Number(loadWeight)
  const isLoadValid = loadWeight.trim() !== '' && Number.isFinite(loadWeightLbs) && loadWeightLbs >= 0
  const canSubmit = Boolean(origin && destination && departure && isLoadValid) && !isSubmitting

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!canSubmit || !origin || !destination) return
    onSubmit({
      origin,
      destination,
      departureTime: fromDateTimeLocalValue(departure),
      loadWeightLbs,
      sampleIntervalMiles: sampleInterval,
    })
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit} aria-label="Plan a trip">
      <LocationSearchInput label="Origin" value={origin} onChange={setOrigin} placeholder="e.g. Chicago, IL" />
      <LocationSearchInput
        label="Destination"
        value={destination}
        onChange={setDestination}
        placeholder="e.g. Denver, CO"
      />

      <div className={styles.row}>
        <label className={styles.field}>
          <span className={styles.label}>Departure</span>
          <input
            className={styles.input}
            type="datetime-local"
            value={departure}
            onChange={(event) => setDeparture(event.target.value)}
            required
          />
        </label>
        <label className={styles.field}>
          <span className={styles.label}>Load weight (lb)</span>
          <input
            className={styles.input}
            type="number"
            inputMode="numeric"
            min={0}
            step={500}
            value={loadWeight}
            onChange={(event) => setLoadWeight(event.target.value)}
            aria-invalid={!isLoadValid}
            required
          />
        </label>
      </div>

      <fieldset className={styles.fieldset}>
        <legend className={styles.label}>Weather checkpoint every</legend>
        <div className={styles.segmented}>
          {SAMPLE_INTERVALS.map((option) => (
            <label key={option} className={styles.segment}>
              <input
                type="radio"
                name="sample-interval"
                value={option}
                checked={sampleInterval === option}
                onChange={() => setSampleInterval(option)}
              />
              <span>{option} mi</span>
            </label>
          ))}
        </div>
      </fieldset>

      <button className={styles.submit} type="submit" disabled={!canSubmit}>
        {isSubmitting ? 'Planning routes…' : 'Find safest route'}
      </button>
    </form>
  )
}
