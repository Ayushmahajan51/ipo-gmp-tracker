const inr = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })

export function rupees(value: string | null): string {
  return value === null ? '-' : `₹${inr.format(Number(value))}`
}

export function signedRupees(value: string | null): string {
  if (value === null) return '-'
  const n = Number(value)
  return `${n > 0 ? '+' : n < 0 ? '−' : ''}₹${inr.format(Math.abs(n))}`
}

export function percent(value: string | null): string {
  if (value === null) return '-'
  const n = Number(value)
  return `${n > 0 ? '+' : ''}${n.toFixed(2)}%`
}

export function shortDate(value: string | null): string {
  if (!value) return '-'
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
}

export function timeAgo(iso: string | null): string {
  if (!iso) return 'never'
  const minutes = Math.round((Date.now() - new Date(iso).getTime()) / 60_000)
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  return `${Math.round(hours / 24)} d ago`
}
