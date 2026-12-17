import type { IpoSummary } from '../api/ipos'
import { signedRupees, timeAgo } from '../lib/format'

export function GmpCell({ summary }: { summary: IpoSummary | null }) {
  if (!summary || summary.consensus_gmp === null) return <span className="muted">-</span>
  const value = Number(summary.consensus_gmp)
  const tone = value > 0 ? 'up' : value < 0 ? 'down' : ''
  const range =
    summary.source_count > 1 ? `${signedRupees(summary.min_gmp)} to ${signedRupees(summary.max_gmp)}` : null
  return (
    <span className="gmp">
      <span className={`gmp-value ${tone}`}>{signedRupees(summary.consensus_gmp)}</span>
      <span className="muted small">
        {summary.source_count} source{summary.source_count === 1 ? '' : 's'}
        {range && ` · ${range}`}
      </span>
      {summary.source_updated_at && (
        <span className="muted small" title={new Date(summary.source_updated_at).toLocaleString('en-IN')}>
          updated {timeAgo(summary.source_updated_at)}
        </span>
      )}
      {summary.is_stale && <span className="badge stale" title="No source updated in the last 6 hours">stale</span>}
    </span>
  )
}
