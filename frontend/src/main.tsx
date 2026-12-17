import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import App from './App.tsx'
import './index.css'

// One client for the whole app (a browser-side singleton, unlike Next's per-request client).
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,           // matches the API's 60-second cache
      refetchOnWindowFocus: false,
      retry: 2,                    // covers Render's cold start
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
)
