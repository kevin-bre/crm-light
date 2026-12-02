export const STAGES = [
  { value: 'qualification', label: 'Qualifizierung' },
  { value: 'needs_analysis', label: 'Bedarfsanalyse' },
  { value: 'proposal', label: 'Angebot' },
  { value: 'negotiation', label: 'Verhandlung' },
  { value: 'won', label: 'Gewonnen' },
  { value: 'lost', label: 'Verloren' },
]

export function stageLabel(value) {
  return STAGES.find((stage) => stage.value === value)?.label ?? value
}

export const ACTIVITY_KINDS = [
  { value: 'call', label: 'Anruf' },
  { value: 'meeting', label: 'Termin' },
  { value: 'email', label: 'E-Mail' },
  { value: 'note', label: 'Notiz' },
]

export function activityLabel(value) {
  return ACTIVITY_KINDS.find((kind) => kind.value === value)?.label ?? value
}

// Today's date as YYYY-MM-DD in local time, the format of <input type="date">.
export function today() {
  return new Date().toLocaleDateString('sv-SE')
}

// An open opportunity whose expected close date has passed. ISO dates compare as text.
export function isOverdue(opportunity) {
  const open = !['won', 'lost'].includes(opportunity.stage)
  return open && opportunity.expected_close_date < today()
}

export function dealCount(count) {
  return count === 1 ? '1 Deal' : `${count} Deals`
}

export function formatCents(cents) {
  return new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(cents / 100)
}

export function formatDate(isoDate) {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString('de-DE')
}

// Parses "1.234,56" as text, so no float rounding can change the amount.
// Returns whole cents, or null if the input is not a valid amount.
export function parseEuroToCents(input) {
  const match = String(input).trim().replace(/\./g, '').match(/^(\d+)(?:,(\d{1,2}))?$/)
  if (!match) return null
  const [, euros, decimals = ''] = match
  return Number(euros) * 100 + Number(decimals.padEnd(2, '0'))
}

export function centsToEuroInput(cents) {
  const decimals = String(cents % 100).padStart(2, '0')
  return `${Math.floor(cents / 100)},${decimals}`
}
