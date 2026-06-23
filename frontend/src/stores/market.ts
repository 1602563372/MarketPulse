import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import {
  API_BASE_URL,
  marketPulseApi,
  type AlertLog,
  type PriceResponse,
  type Rule,
  type RuleCreate,
  type WatchedCoin,
  type WatchedCoinCreate,
} from '@/api/marketPulse'

interface PriceState {
  data: PriceResponse | null
  loading: boolean
  error: string
  updatedAt: string
}

function getErrorMessage(message: unknown) {
  return message instanceof Error ? message.message : String(message)
}

export const useMarketStore = defineStore('market', () => {
  const health = ref<'unknown' | 'ok' | 'error'>('unknown')
  const watchedCoins = ref<WatchedCoin[]>([])
  const pricesBySymbol = ref<Record<string, PriceState>>({})
  const rules = ref<Rule[]>([])
  const logs = ref<AlertLog[]>([])
  const latestPrice = ref<{ symbol: string; price: number } | null>(null)
  const loading = ref(false)
  const watchlistLoading = ref(false)
  const priceLoading = ref(false)
  const rulesLoading = ref(false)
  const error = ref('')

  const enabledRuleCount = computed(() => rules.value.filter((rule) => rule.enabled).length)
  const enabledWatchedCoinCount = computed(() => watchedCoins.value.filter((coin) => coin.enabled).length)
  const latestLog = computed(() => logs.value[0] ?? null)

  function setError(message: unknown) {
    error.value = getErrorMessage(message)
  }

  async function loadHealth() {
    try {
      const response = await marketPulseApi.getHealth()
      health.value = response.status === 'ok' ? 'ok' : 'error'
    } catch (err) {
      health.value = 'error'
      setError(err)
    }
  }

  async function loadWatchlist() {
    watchedCoins.value = await marketPulseApi.listWatchlist()
  }

  async function loadRules() {
    rules.value = await marketPulseApi.listRules()
  }

  async function loadLogs(ruleId?: string) {
    logs.value = await marketPulseApi.listLogs(ruleId)
  }

  async function refreshOverview() {
    loading.value = true
    error.value = ''

    try {
      await Promise.all([loadHealth(), loadWatchlist()])
      await refreshWatchedPrices()
    } catch (err) {
      setError(err)
    } finally {
      loading.value = false
    }
  }

  async function refreshDashboard() {
    loading.value = true
    error.value = ''

    try {
      await Promise.all([loadHealth(), loadWatchlist(), loadRules(), loadLogs()])
      await refreshWatchedPrices()
    } catch (err) {
      setError(err)
    } finally {
      loading.value = false
    }
  }

  async function refreshWatchedPrices() {
    priceLoading.value = true
    error.value = ''

    const symbols = watchedCoins.value.map((coin) => coin.normalized_symbol)

    symbols.forEach((symbol) => {
      const previous = pricesBySymbol.value[symbol]
      pricesBySymbol.value[symbol] = {
        data: previous?.data ?? null,
        loading: true,
        error: '',
        updatedAt: previous?.updatedAt ?? '',
      }
    })

    const results = await Promise.allSettled(
      symbols.map(async (symbol) => {
        try {
          const data = await marketPulseApi.getPrice(symbol)
          return { symbol, data }
        } catch (error) {
          throw { symbol, error }
        }
      }),
    )

    results.forEach((result) => {
      if (result.status === 'fulfilled') {
        const { symbol, data } = result.value
        pricesBySymbol.value[symbol] = {
          data,
          loading: false,
          error: '',
          updatedAt: new Date().toISOString(),
        }
        return
      }

      const reason = result.reason as { symbol?: string; error?: unknown }
      const symbol = reason.symbol
      if (!symbol) return

      pricesBySymbol.value[symbol] = {
        data: pricesBySymbol.value[symbol]?.data ?? null,
        loading: false,
        error: getErrorMessage(reason.error ?? result.reason),
        updatedAt: pricesBySymbol.value[symbol]?.updatedAt ?? '',
      }
    })

    priceLoading.value = false
  }

  async function queryPrice(symbol: string) {
    error.value = ''
    latestPrice.value = await marketPulseApi.getPrice(symbol)
  }

  async function addWatchedCoin(coin: WatchedCoinCreate) {
    watchlistLoading.value = true
    error.value = ''

    try {
      await marketPulseApi.createWatchlistItem(coin)
      await loadWatchlist()
      await refreshWatchedPrices()
    } catch (err) {
      setError(err)
      throw err
    } finally {
      watchlistLoading.value = false
    }
  }

  async function toggleWatchedCoin(coin: WatchedCoin) {
    error.value = ''
    const updated = await marketPulseApi.updateWatchlistItem(coin.normalized_symbol, {
      enabled: !coin.enabled,
    })
    watchedCoins.value = watchedCoins.value.map((item) =>
      item.normalized_symbol === updated.normalized_symbol ? updated : item,
    )
  }

  async function removeWatchedCoin(symbol: string) {
    watchlistLoading.value = true
    error.value = ''

    try {
      const deleted = await marketPulseApi.deleteWatchlistItem(symbol)
      watchedCoins.value = watchedCoins.value.filter(
        (coin) => coin.normalized_symbol !== deleted.normalized_symbol,
      )
      delete pricesBySymbol.value[deleted.normalized_symbol]
    } catch (err) {
      setError(err)
      throw err
    } finally {
      watchlistLoading.value = false
    }
  }

  async function createRule(rule: RuleCreate) {
    rulesLoading.value = true
    error.value = ''

    try {
      await marketPulseApi.createRule(rule)
      await loadRules()
    } catch (err) {
      setError(err)
      throw err
    } finally {
      rulesLoading.value = false
    }
  }

  async function toggleRule(rule: Rule) {
    error.value = ''
    const updated = await marketPulseApi.updateRule(rule.id, { enabled: !rule.enabled })
    rules.value = rules.value.map((item) => (item.id === updated.id ? updated : item))
  }

  async function removeRule(ruleId: string) {
    error.value = ''
    await marketPulseApi.deleteRule(ruleId)
    rules.value = rules.value.filter((rule) => rule.id !== ruleId)
    logs.value = logs.value.filter((log) => log.rule_id !== ruleId)
  }

  async function refreshRulesPage(ruleId?: string) {
    rulesLoading.value = true
    error.value = ''

    try {
      await Promise.all([loadRules(), loadLogs(ruleId), loadWatchlist()])
    } catch (err) {
      setError(err)
    } finally {
      rulesLoading.value = false
    }
  }

  async function refreshLogs(ruleId?: string) {
    error.value = ''
    logs.value = await marketPulseApi.listLogs(ruleId)
  }

  return {
    apiBaseUrl: API_BASE_URL,
    health,
    watchedCoins,
    pricesBySymbol,
    rules,
    logs,
    latestPrice,
    loading,
    watchlistLoading,
    priceLoading,
    rulesLoading,
    error,
    enabledRuleCount,
    enabledWatchedCoinCount,
    latestLog,
    addWatchedCoin,
    createRule,
    loadHealth,
    loadRules,
    loadWatchlist,
    queryPrice,
    refreshDashboard,
    refreshLogs,
    refreshOverview,
    refreshRulesPage,
    refreshWatchedPrices,
    removeRule,
    removeWatchedCoin,
    toggleRule,
    toggleWatchedCoin,
  }
})
