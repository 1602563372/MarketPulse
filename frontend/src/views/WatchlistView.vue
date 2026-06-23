<script setup lang="ts">
import { onMounted, reactive } from 'vue'

import AppShell from '@/components/AppShell.vue'
import { useMarketStore } from '@/stores/market'

const market = useMarketStore()

const coinForm = reactive({
  symbol: 'BTC-USDT',
  enabled: true,
  note: '',
})

function resetCoinForm() {
  coinForm.symbol = 'BTC-USDT'
  coinForm.enabled = true
  coinForm.note = ''
}

async function submitCoin() {
  await market.addWatchedCoin({
    symbol: coinForm.symbol.trim(),
    enabled: coinForm.enabled,
    note: coinForm.note.trim(),
  })
  resetCoinForm()
}

function formatDate(value: string) {
  if (!value) return '-'
  return new Intl.DateTimeFormat('zh-CN', {
    dateStyle: 'short',
    timeStyle: 'medium',
  }).format(new Date(value))
}

onMounted(() => {
  void market.loadWatchlist()
})
</script>

<template>
  <AppShell title="关注币管理" subtitle="添加、启停或删除需要持续展示行情的交易对。">
    <template #actions>
      <button class="secondary-button" type="button" :disabled="market.watchlistLoading" @click="market.loadWatchlist">
        刷新
      </button>
    </template>

    <section class="panel">
      <div class="panel-heading">
        <div>
          <h2>新增关注币</h2>
          <p>支持 BTC-USDT、BTC/USDT、BTCUSDT 等格式。</p>
        </div>
      </div>

      <form class="stack-form" @submit.prevent="submitCoin">
        <label>
          <span>交易对</span>
          <input v-model.trim="coinForm.symbol" required type="text" placeholder="BTC-USDT" />
        </label>
        <label>
          <span>备注</span>
          <input v-model.trim="coinForm.note" type="text" placeholder="可选" />
        </label>
        <label class="checkbox-label">
          <input v-model="coinForm.enabled" type="checkbox" />
          启用
        </label>
        <button class="primary-button" type="submit" :disabled="market.watchlistLoading">添加</button>
      </form>
    </section>

    <section class="panel">
      <div class="panel-heading">
        <div>
          <h2>关注列表</h2>
          <p>共 {{ market.watchedCoins.length }} 个交易对。</p>
        </div>
      </div>

      <div class="table-shell">
        <table>
          <thead>
            <tr>
              <th>交易对</th>
              <th>标准交易对</th>
              <th>状态</th>
              <th>备注</th>
              <th>更新时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="coin in market.watchedCoins" :key="coin.normalized_symbol">
              <td>{{ coin.symbol }}</td>
              <td>
                <code>{{ coin.normalized_symbol }}</code>
              </td>
              <td>
                <span :class="['badge', coin.enabled ? 'badge-on' : 'badge-off']">
                  {{ coin.enabled ? '启用' : '停用' }}
                </span>
              </td>
              <td>{{ coin.note || '-' }}</td>
              <td>{{ formatDate(coin.updated_at) }}</td>
              <td>
                <div class="actions">
                  <button class="secondary-button small" type="button" @click="market.toggleWatchedCoin(coin)">
                    {{ coin.enabled ? '停用' : '启用' }}
                  </button>
                  <button
                    class="danger-button small"
                    type="button"
                    @click="market.removeWatchedCoin(coin.normalized_symbol)"
                  >
                    删除
                  </button>
                </div>
              </td>
            </tr>
            <tr v-if="market.watchedCoins.length === 0">
              <td colspan="6" class="empty-cell">暂无关注币</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </AppShell>
</template>
