import { useDeferredValue, useEffect, useState } from 'react'

import { type Board, useIpos } from '../api/ipos'
import { IpoTable, type SortKey } from '../components/IpoTable'
import { timeAgo } from '../lib/format'

const TABS = [
  { label: 'Live', status: 'open,upcoming' },
  { label: 'Open', status: 'open' },
  { label: 'Upcoming', status: 'upcoming' },
  { label: 'Closed', status: 'closed' },
  { label: 'Listed', status: 'listed' },
  { label: 'All', status: '' },
]

// Render's free plan sleeps when idle; the first request can take a while.
function useSlowFlag(loading: boolean, afterMs = 4000) {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    if (!loading) return
    const timer = setTimeout(() => setSlow(true), afterMs)
    return () => {
      clearTimeout(timer)
      setSlow(false) // reset when loading finishes, ready for the next slow load
    }
  }, [loading, afterMs])
  return loading && slow
}

export function IpoListPage() {
  const [status, setStatus] = useState(TABS[0].status)
  const [board, setBoard] = useState<Board | ''>('')
  const [search, setSearch] = useState('')
  const [sortKey, setSortKey] = useState<SortKey>('open_date')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc')
  const deferredSearch = useDeferredValue(search)  // typing stays smooth; the query follows

  const { data, isPending, isError, error, isFetching, dataUpdatedAt, refetch } = useIpos({
    status,
    board,
    search: deferredSearch.trim(),
    order_by: sortKey,
    sort_order: sortOrder,
  })
  const slow = useSlowFlag(isPending)

  const onSort = (key: SortKey) => {
    if (key === sortKey) setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')
    else {
      setSortKey(key)
      setSortOrder(key === 'name' ? 'asc' : 'desc')
    }
  }

  const lastScraped = data?.results
    .map((ipo) => ipo.summary?.last_scraped_at)
    .filter((t): t is string => Boolean(t))
    .sort()
    .at(-1) ?? null

  return (
    <main>
      <header>
        <h1>IPO GMP Tracker</h1>
        <p className="muted">
          Grey market premium from several sources, combined as the median.
          {lastScraped && <> Last update {timeAgo(lastScraped)}.</>}
          {isFetching && !isPending && <span className="small"> Refreshing…</span>}
        </p>
      </header>

      <div className="controls">
        <nav className="tabs">
          {TABS.map((tab) => (
            <button
              key={tab.label}
              className={tab.status === status ? 'active' : ''}
              onClick={() => setStatus(tab.status)}
            >
              {tab.label}
            </button>
          ))}
        </nav>
        <select value={board} onChange={(e) => setBoard(e.target.value as Board | '')} aria-label="Board">
          <option value="">All boards</option>
          <option value="mainboard">Mainboard</option>
          <option value="sme">SME</option>
        </select>
        <input
          type="search"
          placeholder="Search IPO"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {isPending && <p className="empty">{slow ? 'Waking up the server, this can take up to a minute…' : 'Loading…'}</p>}
      {isError && (
        <p className="error">
          Couldn't load IPOs: {error.message} <button onClick={() => refetch()}>Try again</button>
        </p>
      )}
      {data && <IpoTable ipos={data.results} sortKey={sortKey} sortOrder={sortOrder} onSort={onSort} />}

      <p className="attribution">
        IPO data by{' '}
        <a href="https://www.ipoguru.in/" target="_blank" rel="noopener">
          IPO Guru
        </a>
      </p>

      <footer className="muted small">
        GMP is unofficial grey-market data. It is indicative only and is not investment advice.
        Estimates = upper price band + median GMP across sources.
        {dataUpdatedAt > 0 && <> Page data fetched {timeAgo(new Date(dataUpdatedAt).toISOString())}.</>}
      </footer>
    </main>
  )
}
