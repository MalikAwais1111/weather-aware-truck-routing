import { useId, useState, type KeyboardEvent } from 'react'

import { PLACE_SEARCH_MIN_LENGTH } from '../../constants/config'
import { usePlaceSearch } from '../../hooks/usePlaceSearch'
import type { Place } from '../../types/place'
import styles from './LocationSearchInput.module.css'

interface LocationSearchInputProps {
  label: string
  value: Place | null
  onChange: (place: Place | null) => void
  placeholder?: string
}

export function LocationSearchInput({ label, value, onChange, placeholder }: LocationSearchInputProps) {
  const inputId = useId()
  const listboxId = useId()
  const [text, setText] = useState(value?.label ?? '')
  const [isOpen, setIsOpen] = useState(false)
  const [activeIndex, setActiveIndex] = useState(-1)
  const { places, isSearching, error } = usePlaceSearch(value ? '' : text)

  const showList = isOpen && !value && text.trim().length >= PLACE_SEARCH_MIN_LENGTH

  const select = (place: Place) => {
    setText(place.label)
    setIsOpen(false)
    setActiveIndex(-1)
    onChange(place)
  }

  const handleTextChange = (next: string) => {
    setText(next)
    setIsOpen(true)
    setActiveIndex(-1)
    if (value) onChange(null)
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (!showList || places.length === 0) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActiveIndex((index) => (index + 1) % places.length)
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex((index) => (index <= 0 ? places.length - 1 : index - 1))
    } else if (event.key === 'Enter' && activeIndex >= 0) {
      event.preventDefault()
      select(places[activeIndex])
    } else if (event.key === 'Escape') {
      setIsOpen(false)
    }
  }

  return (
    <div className={styles.field}>
      <label htmlFor={inputId} className={styles.label}>
        {label}
      </label>
      <input
        id={inputId}
        className={styles.input}
        type="text"
        role="combobox"
        autoComplete="off"
        aria-autocomplete="list"
        aria-expanded={showList}
        aria-controls={listboxId}
        aria-activedescendant={activeIndex >= 0 ? `${listboxId}-${activeIndex}` : undefined}
        placeholder={placeholder}
        value={text}
        onChange={(event) => handleTextChange(event.target.value)}
        onFocus={() => setIsOpen(true)}
        onBlur={() => setIsOpen(false)}
        onKeyDown={handleKeyDown}
      />
      {showList && (
        <ul id={listboxId} role="listbox" className={styles.listbox}>
          {places.map((place, index) => (
            <li
              key={`${place.label}-${place.lat}-${place.lon}`}
              id={`${listboxId}-${index}`}
              role="option"
              aria-selected={index === activeIndex}
              className={styles.option}
              onMouseDown={(event) => {
                event.preventDefault()
                select(place)
              }}
            >
              {place.label}
            </li>
          ))}
          {places.length === 0 && (
            <li className={styles.hint}>
              {isSearching ? 'Searching…' : error ? 'Place search is unavailable right now.' : 'No matching places.'}
            </li>
          )}
        </ul>
      )}
    </div>
  )
}
