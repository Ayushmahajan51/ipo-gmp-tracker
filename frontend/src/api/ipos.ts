import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { apiGet } from './client'

// Money comes as strings ("126.00") so no float rounding happens in JSON.
export type Money = string | null
export type IpoStatus = 'upcoming' | 'open' | 'closed' | 'listed'
export type Board = 'mainboard' | 'sme'

export interface IpoSummary {
  consensus_gmp: Money
  min_gmp: Money
  max_gmp: Money
  source_count: number
  est_listing_price: Money
  est_gain_pct: Money
  is_stale: boolean
  last_scraped_at: string | null
  source_updated_at: string | null
}

export interface Ipo {
  id: number
  name: string
  slug: string
  board: Board
  status: IpoStatus
  price_band_low: Money
  price_band_high: Money
  lot_size: number | null
  min_investment: Money
  open_date: string | null
  close_date: string | null
  listing_date: string | null
  summary: IpoSummary | null
}

export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface IpoFilters {
  status?: string        // "open,upcoming"
  board?: Board | ''
  search?: string
  order_by?: string
  sort_order?: 'asc' | 'desc'
}

export function useIpos(filters: IpoFilters) {
  return useQuery({
    queryKey: ['ipos', filters],              // new filters = new cache entry
    queryFn: () => apiGet<Paginated<Ipo>>('/api/v1/ipos/', { ...filters, l: 200 }),
    placeholderData: keepPreviousData,        // keep the old table while the new filter loads
    refetchInterval: 3 * 60_000,              // GMP changes during the day; poll every 3 min
  })
}
