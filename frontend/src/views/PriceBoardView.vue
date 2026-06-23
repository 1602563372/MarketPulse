<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import AppShell from '@/components/AppShell.vue'
import { useMarketStore } from '@/stores/market'

const market = useMarketStore()
const isRefreshing = ref(false)
let refreshTimer: ReturnType<typeof window.setInterval> | undefined

const healthLabel = computed(() => {
  if (market.health === 'ok') return '正常'
  if (market.health === 'error') return '异常'
  return '未知'
})

function formatPrice(value?: number) {
  if (value === undefined) return '-'
  return new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 8,
  }).format(value)
}

function formatTime(value: string) {
  if (!value) return '-'
  return new Intl.DateTimeFormat('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  }).format(new Date(value))
}

async function refreshBoard() {
  if (isRefreshing.value) return

  isRefreshing.value = true
  try {
    await market.loadHealth()
    await market.loadWatchlist()
    await market.refreshWatchedPrices()
  } finally {
    isRefreshing.value = false
  }
}

onMounted(() => {
  void refreshBoard()
  refreshTimer = window.setInterval(() => {
    void refreshBoard()
  }, 5000)
})

onBeforeUnmount(() => {
  if (refreshTimer) {
    window.clearInterval(refreshTimer)
  }
})
</script>

<template>
  <AppShell title="行情查询" subtitle="所有关注币会在当前页面每 5 秒自动刷新一次。">
    <template #actions>
      <button class="primary-button" type="button" :disabled="isRefreshing" @click="refreshBoard">
        刷新
      </button>
    </template>

    <section class="metrics-grid" aria-label="行情总览">
      <div class="metric">
        <span>服务状态</span>
        <strong :class="['status-text', market.health]">{{ healthLabel }}</strong>
      </div>
      <div class="metric">
        <span>关注币</span>
        <strong>{{ market.watchedCoins.length }}</strong>
      </div>
      <div class="metric">
        <span>启用关注</span>
        <strong>{{ market.enabledWatchedCoinCount }}</strong>
      </div>
      <div class="metric">
        <span>刷新周期</span>
        <strong>5s</strong>
      </div>
    </section>

    <section v-if="market.watchedCoins.length" class="coin-grid" aria-label="关注币价格">
      <article v-for="coin in market.watchedCoins" :key="coin.normalized_symbol" class="coin-card">
        <div class="coin-head">
          <div>
            <strong>{{ coin.symbol }}</strong>
            <code>{{ coin.normalized_symbol }}</code>
          </div>
          <span :class="['badge', coin.enabled ? 'badge-on' : 'badge-off']">
            {{ coin.enabled ? '启用' : '停用' }}
          </span>
        </div>

        <div class="coin-price">
          <span class="muted">当前价格</span>
          <strong>
            {{ formatPrice(market.pricesBySymbol[coin.normalized_symbol]?.data?.price) }}
          </strong>
        </div>

        <div class="coin-meta">
          <span>{{ coin.note || '无备注' }}</span>
          <span>
            {{ market.pricesBySymbol[coin.normalized_symbol]?.loading ? '刷新中' : '更新时间' }}
            {{ formatTime(market.pricesBySymbol[coin.normalized_symbol]?.updatedAt || '') }}
          </span>
        </div>

        <p v-if="market.pricesBySymbol[coin.normalized_symbol]?.error" class="coin-error">
          {{ market.pricesBySymbol[coin.normalized_symbol]?.error }}
        </p>
      </article>
    </section>

    <section v-else class="empty-state">暂无关注币，请先到关注币管理页面添加。</section>
  </AppShell>
</template>

<style scoped>
.status-text.ok {
  color: #16836f;
}

.status-text.error {
  color: #b42318;
}

.status-text.unknown {
  color: #8a5a00;
}

.coin-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(220px, 1fr));
  gap: 14px;
}

.coin-card {
  padding: 18px;
  display: grid;
  gap: 18px;
}

.coin-head {
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: 12px;
}

.coin-head strong,
.coin-head code {
  display: block;
}

.coin-head strong {
  font-size: 18px;
}

.coin-head code {
  margin-top: 5px;
  color: #667178;
}

.coin-price {
  display: grid;
  gap: 8px;
}

.coin-price strong {
  font-size: 28px;
  line-height: 1.1;
}

.coin-meta {
  display: grid;
  gap: 5px;
  color: #667178;
  font-size: 13px;
}

.coin-error {
  margin: 0;
  color: #9f1d12;
  font-size: 13px;
}

@media (max-width: 1100px) {
  .coin-grid {
    grid-template-columns: repeat(2, minmax(220px, 1fr));
  }
}

@media (max-width: 620px) {
  .coin-grid {
    grid-template-columns: 1fr;
  }
}
</style>
