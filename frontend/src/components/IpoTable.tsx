import type { Ipo } from '../api/ipos'
import { percent, rupees, shortDate } from '../lib/format'
import { GmpCell } from './GmpCell'

export type SortKey = 'open_date' | 'consensus_gmp' | 'est_gain_pct' | 'name'

interface Props {
  ipos: Ipo[]
  sortKey: SortKey
  sortOrder: 'asc' | 'desc'
  onSort: (key: SortKey) => void
}

function SortHeader({ label, column, ...props }: { label: string; column: SortKey } & Omit<Props, 'ipos'>) {
  const active = props.sortKey === column
  return (
    <th>
      <button className={`sort ${active ? 'active' : ''}`} onClick={() => props.onSort(column)}>
        {label} {active ? (props.sortOrder === 'asc' ? '↑' : '↓') : ''}
      </button>
    </th>
  )
}

export function IpoTable({ ipos, ...sort }: Props) {
  if (ipos.length === 0) return <p className="empty">No IPOs match these filters.</p>
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <SortHeader label="IPO" column="name" {...sort} />
            <SortHeader label="Dates" column="open_date" {...sort} />
            <th>Price band</th>
            <th>Lot / min. investment</th>
            <SortHeader label="GMP" column="consensus_gmp" {...sort} />
            <th>Est. listing</th>
            <SortHeader label="Est. gain" column="est_gain_pct" {...sort} />
          </tr>
        </thead>
        <tbody>
          {ipos.map((ipo) => {
            const gain = ipo.summary?.est_gain_pct ?? null
            return (
              <tr key={ipo.id}>
                <td>
                  <div className="name">{ipo.name}</div>
                  <span className={`badge ${ipo.board}`}>{ipo.board === 'sme' ? 'SME' : 'Mainboard'}</span>{' '}
                  <span className={`badge status-${ipo.status}`}>{ipo.status}</span>
                </td>
                <td>
                  {shortDate(ipo.open_date)} – {shortDate(ipo.close_date)}
                  <div className="muted small">Listing {shortDate(ipo.listing_date)}</div>
                </td>
                <td>
                  {ipo.price_band_low === ipo.price_band_high
                    ? rupees(ipo.price_band_high)
                    : `${rupees(ipo.price_band_low)} – ${rupees(ipo.price_band_high)}`}
                </td>
                <td>
                  {ipo.lot_size ?? '-'}
                  <div className="muted small">{rupees(ipo.min_investment)}</div>
                </td>
                <td><GmpCell summary={ipo.summary} /></td>
                <td>{rupees(ipo.summary?.est_listing_price ?? null)}</td>
                <td className={gain === null ? '' : Number(gain) >= 0 ? 'up' : 'down'}>{percent(gain)}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
