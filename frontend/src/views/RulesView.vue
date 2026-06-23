<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import type { RuleCondition, RuleCreate, WatchedCoin } from '@/api/marketPulse'
import AppShell from '@/components/AppShell.vue'
import { useMarketStore } from '@/stores/market'

const market = useMarketStore()
const coinSearch = ref('')
const coinDropdownOpen = ref(false)
const formError = ref('')

const ruleForm = reactive({
  symbol: '',
  condition: 'above' as RuleCondition,
  target_price: 1,
  enabled: true,
  cooldown_seconds: 600,
})

const conditionLabels: Record<RuleCondition, string> = {
  above: '高于或等于',
  below: '低于或等于',
}

const filteredWatchedCoins = computed(() => {
  const keyword = coinSearch.value.trim().toUpperCase()
  if (!keyword) return market.watchedCoins

  return market.watchedCoins.filter((coin) => {
    const haystack = `${coin.symbol} ${coin.normalized_symbol} ${coin.note}`.toUpperCase()
    return haystack.includes(keyword)
  })
})

const selectedWatchedCoin = computed(() => {
  const normalized = normalizeSymbolInput(coinSearch.value)
  return market.watchedCoins.find((coin) => coin.normalized_symbol === normalized) ?? null
})

const canSubmitRule = computed(() => Boolean(selectedWatchedCoin.value) && !market.rulesLoading)

function normalizeSymbolInput(value: string) {
  return value.trim().toUpperCase().replace(/[-/]/g, '')
}

function formatPrice(value: number) {
  return new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 8,
  }).format(value)
}

function formatDate(value: string) {
  if (!value) return '-'
  return new Intl.DateTimeFormat('zh-CN', {
    dateStyle: 'short',
    timeStyle: 'medium',
  }).format(new Date(value))
}

function resetRuleForm() {
  selectDefaultCoin()
  ruleForm.condition = 'above'
  ruleForm.target_price = 1
  ruleForm.enabled = true
  ruleForm.cooldown_seconds = 600
}

function selectDefaultCoin() {
  const firstCoin = market.watchedCoins[0]
  ruleForm.symbol = firstCoin?.symbol ?? ''
  coinSearch.value = firstCoin?.symbol ?? ''
}

function selectCoin(coin: WatchedCoin) {
  ruleForm.symbol = coin.symbol
  coinSearch.value = coin.symbol
  coinDropdownOpen.value = false
  formError.value = ''
}

function handleCoinBlur() {
  window.setTimeout(() => {
    coinDropdownOpen.value = false
  }, 120)
}

function handleCoinInput() {
  formError.value = ''
  coinDropdownOpen.value = true
  const matchedCoin = selectedWatchedCoin.value
  ruleForm.symbol = matchedCoin?.symbol ?? ''
}

async function submitRule() {
  const coin = selectedWatchedCoin.value
  if (!coin) {
    formError.value = '只能选择已关注的币，请先在下拉列表中选择。'
    return
  }

  const payload: RuleCreate = {
    symbol: coin.symbol,
    condition: ruleForm.condition,
    target_price: ruleForm.target_price,
    enabled: ruleForm.enabled,
    cooldown_seconds: ruleForm.cooldown_seconds,
  }

  await market.createRule(payload)
  resetRuleForm()
}

onMounted(() => {
  void market.refreshRulesPage().then(() => {
    if (!ruleForm.symbol) {
      selectDefaultCoin()
    }
  })
})
</script>

<template>
  <AppShell title="规则管理" subtitle="维护价格预警规则，并查看对应的告警日志。">
    <template #actions>
      <button
        class="secondary-button"
        type="button"
        :disabled="market.rulesLoading"
        @click="market.refreshRulesPage().then(selectDefaultCoin)"
      >
        刷新
      </button>
    </template>

    <section class="metrics-grid" aria-label="规则指标">
      <div class="metric">
        <span>规则总数</span>
        <strong>{{ market.rules.length }}</strong>
      </div>
      <div class="metric">
        <span>启用规则</span>
        <strong>{{ market.enabledRuleCount }}</strong>
      </div>
      <div class="metric">
        <span>告警日志</span>
        <strong>{{ market.logs.length }}</strong>
      </div>
      <div class="metric">
        <span>最近告警</span>
        <strong>{{ market.latestLog ? formatDate(market.latestLog.created_at) : '-' }}</strong>
      </div>
    </section>

    <section class="panel">
      <div class="panel-heading">
        <div>
          <h2>新增规则</h2>
          <p>同一交易对可以配置多条不同条件的预警规则。</p>
        </div>
      </div>

      <form class="stack-form" @submit.prevent="submitRule">
        <label class="coin-combobox">
          <span>交易对</span>
          <input
            v-model.trim="coinSearch"
            required
            autocomplete="off"
            type="text"
            placeholder="搜索已关注的币"
            @blur="handleCoinBlur"
            @focus="coinDropdownOpen = true"
            @input="handleCoinInput"
          />
          <div v-if="coinDropdownOpen" class="coin-options">
            <button
              v-for="coin in filteredWatchedCoins"
              :key="coin.normalized_symbol"
              class="coin-option"
              type="button"
              @mousedown.prevent="selectCoin(coin)"
            >
              <span>{{ coin.symbol }}</span>
              <code>{{ coin.normalized_symbol }}</code>
            </button>
            <div v-if="filteredWatchedCoins.length === 0" class="coin-option-empty">没有匹配的关注币</div>
          </div>
        </label>
        <label>
          <span>条件</span>
          <select v-model="ruleForm.condition">
            <option value="above">高于或等于</option>
            <option value="below">低于或等于</option>
          </select>
        </label>
        <label>
          <span>目标价</span>
          <input v-model.number="ruleForm.target_price" min="0.00000001" required step="any" type="number" />
        </label>
        <label>
          <span>冷却秒数</span>
          <input v-model.number="ruleForm.cooldown_seconds" min="0" required step="1" type="number" />
        </label>
        <label class="checkbox-label">
          <input v-model="ruleForm.enabled" type="checkbox" />
          启用
        </label>
        <button class="primary-button" type="submit" :disabled="!canSubmitRule">新增</button>
      </form>

      <p v-if="formError" class="form-error">{{ formError }}</p>
      <p v-if="market.watchedCoins.length === 0" class="form-error">暂无关注币，请先到关注币管理页面添加。</p>
    </section>

    <section class="panel">
      <div class="panel-heading">
        <div>
          <h2>规则列表</h2>
        </div>
      </div>

      <div class="table-shell">
        <table>
          <thead>
            <tr>
              <th>交易对</th>
              <th>条件</th>
              <th>目标价</th>
              <th>状态</th>
              <th>冷却</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="rule in market.rules" :key="rule.id">
              <td>{{ rule.symbol }}</td>
              <td>{{ conditionLabels[rule.condition] }}</td>
              <td>{{ formatPrice(rule.target_price) }}</td>
              <td>
                <span :class="['badge', rule.enabled ? 'badge-on' : 'badge-off']">
                  {{ rule.enabled ? '启用' : '停用' }}
                </span>
              </td>
              <td>{{ rule.cooldown_seconds }}s</td>
              <td>
                <div class="actions">
                  <button class="secondary-button small" type="button" @click="market.toggleRule(rule)">
                    {{ rule.enabled ? '停用' : '启用' }}
                  </button>
                  <button class="danger-button small" type="button" @click="market.removeRule(rule.id)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="market.rules.length === 0">
              <td colspan="6" class="empty-cell">暂无规则</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <div class="panel-heading">
        <div>
          <h2>告警日志</h2>
        </div>
      </div>

      <div class="table-shell">
        <table>
          <thead>
            <tr>
              <th>时间</th>
              <th>交易对</th>
              <th>当前价</th>
              <th>目标价</th>
              <th>消息</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in market.logs" :key="`${log.rule_id}-${log.created_at}-${log.current_price}`">
              <td>{{ formatDate(log.created_at) }}</td>
              <td>{{ log.normalized_symbol }}</td>
              <td>{{ formatPrice(log.current_price) }}</td>
              <td>{{ formatPrice(log.target_price) }}</td>
              <td>{{ log.message }}</td>
            </tr>
            <tr v-if="market.logs.length === 0">
              <td colspan="5" class="empty-cell">暂无告警日志</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </AppShell>
</template>

<style scoped>
.coin-combobox {
  position: relative;
  min-width: 220px;
}

.coin-options {
  position: absolute;
  z-index: 10;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  max-height: 240px;
  overflow-y: auto;
  border: 1px solid #cbd4d8;
  border-radius: 8px;
  background: #ffffff;
  box-shadow: 0 12px 28px rgb(22 36 44 / 14%);
  padding: 6px;
}

.coin-option {
  width: 100%;
  min-height: 42px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border-radius: 6px;
  background: transparent;
  color: #1d252c;
  font-weight: 700;
  text-align: left;
}

.coin-option:hover {
  background: #edf5f4;
}

.coin-option code {
  color: #667178;
  font-weight: 600;
}

.coin-option-empty {
  padding: 12px 10px;
  color: #667178;
  font-size: 13px;
}

.form-error {
  margin: 0;
  color: #9f1d12;
  font-size: 13px;
}

@media (max-width: 560px) {
  .coin-combobox {
    min-width: 0;
  }
}
</style>
