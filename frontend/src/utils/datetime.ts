const QUARTER_HOUR_MS = 15 * 60 * 1000
const HOUR_MS = 60 * 60 * 1000

export function toDateTimeLocalValue(date: Date): string {
  const offsetMs = date.getTimezoneOffset() * 60 * 1000
  return new Date(date.getTime() - offsetMs).toISOString().slice(0, 16)
}

export function fromDateTimeLocalValue(value: string): string {
  return new Date(value).toISOString()
}

export function nextQuarterHour(from: Date = new Date()): Date {
  return new Date(Math.ceil(from.getTime() / QUARTER_HOUR_MS) * QUARTER_HOUR_MS)
}

export function addHours(iso: string, hours: number): Date {
  return new Date(new Date(iso).getTime() + hours * HOUR_MS)
}
