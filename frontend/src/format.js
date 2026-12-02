// The values must match the Stage enum in backend/app/models.py.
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
  // The Swedish locale happens to write dates exactly as YYYY-MM-DD.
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

// 125050 -> "1.250,50 €". Dividing by 100 is only for display, never for storing.
export function formatCents(cents) {
  return new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(cents / 100)
}

// "2027-01-15" -> "15.1.2027". The added time makes the browser read the date as
// local time; a bare date would count as UTC and could show the previous day.
export function formatDate(isoDate) {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString('de-DE')
}

// Parses "1.234,56" as text, so no float rounding can change the amount.
// Returns whole cents, or null if the input is not a valid amount.
export function parseEuroToCents(input) {
  // Remove thousands dots, then expect digits, optionally followed by a comma and
  // one or two decimal digits. A minus sign or letters do not match.
  const match = String(input).trim().replace(/\./g, '').match(/^(\d+)(?:,(\d{1,2}))?$/)
  if (!match) return null
  const [, euros, decimals = ''] = match
  // ",5" means 50 cents, so a single decimal digit is filled up with a zero.
  return Number(euros) * 100 + Number(decimals.padEnd(2, '0'))
}

// 125050 -> "1250,50" and 300000 -> "3000": the plain form for typing, without
// thousands dots, which would end up in the wrong place while editing.
export function centsToPlainEuroInput(cents) {
  const euros = Math.floor(cents / 100)
  const rest = cents % 100
  return rest ? `${euros},${String(rest).padStart(2, '0')}` : String(euros)
}

// 125050 -> "1.250,50", the format the amount field of the form shows.
// parseEuroToCents reads this format back, so the two functions fit together.
export function centsToEuroInput(cents) {
  return new Intl.NumberFormat('de-DE', { minimumFractionDigits: 2 }).format(cents / 100)
}
