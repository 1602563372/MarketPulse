const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8001').replace(
  /\/$/,
  '',
)

export type RuleCondition = 'above' | 'below'

export interface Rule {
  id: string
  symbol: string
  condition: RuleCondition
  target_price: number
  enabled: boolean
  cooldown_seconds: number
}

export interface RuleCreate {
  symbol: string
  condition: RuleCondition
  target_price: number
  enabled: boolean
  cooldown_seconds?: number
}

export type RuleUpdate = Partial<RuleCreate>

export interface AlertLog {
  rule_id: string
  symbol: string
  normalized_symbol: string
  condition: RuleCondition
  target_price: number
  current_price: number
  message: string
  created_at: string
}

export interface PriceResponse {
  symbol: string
  price: number
}

export interface WatchedCoin {
  symbol: string
  normalized_symbol: string
  enabled: boolean
  note: string
  created_at: string
  updated_at: string
}

export interface WatchedCoinCreate {
  symbol: string
  enabled: boolean
  note?: string
}

export type WatchedCoinUpdate = Partial<Pick<WatchedCoinCreate, 'enabled' | 'note'>>

export interface HealthResponse {
  status: string
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)

  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`

    try {
      const data = (await response.json()) as { detail?: string }
      if (data.detail) {
        message = data.detail
      }
    } catch {
      const text = await response.text()
      if (text) {
        message = text
      }
    }

    throw new Error(message)
  }

  return (await response.json()) as T
}

export const marketPulseApi = {
  getHealth() {
    return request<HealthResponse>('/health')
  },

  getPrice(symbol: string) {
    return request<PriceResponse>(`/prices/${encodeURIComponent(symbol)}`)
  },

  listWatchlist(onlyEnabled = false) {
    const query = onlyEnabled ? '?only_enabled=true' : ''
    return request<WatchedCoin[]>(`/watchlist${query}`)
  },

  createWatchlistItem(coin: WatchedCoinCreate) {
    return request<WatchedCoin>('/watchlist', {
      method: 'POST',
      body: JSON.stringify(coin),
    })
  },

  updateWatchlistItem(symbol: string, updates: WatchedCoinUpdate) {
    return request<WatchedCoin>(`/watchlist/${encodeURIComponent(symbol)}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    })
  },

  deleteWatchlistItem(symbol: string) {
    return request<WatchedCoin>(`/watchlist/${encodeURIComponent(symbol)}`, {
      method: 'DELETE',
    })
  },

  listRules() {
    return request<Rule[]>('/rules')
  },

  createRule(rule: RuleCreate) {
    return request<Rule>('/rules', {
      method: 'POST',
      body: JSON.stringify(rule),
    })
  },

  updateRule(ruleId: string, updates: RuleUpdate) {
    return request<Rule>(`/rules/${encodeURIComponent(ruleId)}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    })
  },

  deleteRule(ruleId: string) {
    return request<Rule>(`/rules/${encodeURIComponent(ruleId)}`, {
      method: 'DELETE',
    })
  },

  listLogs(ruleId?: string) {
    const path = ruleId ? `/logs/${encodeURIComponent(ruleId)}` : '/logs'
    return request<AlertLog[]>(path)
  },
}

export { API_BASE_URL }
