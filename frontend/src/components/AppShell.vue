<script setup lang="ts">
import { RouterLink } from 'vue-router'

import { useMarketStore } from '@/stores/market'

defineProps<{
  title: string
  subtitle: string
}>()

const market = useMarketStore()
</script>

<template>
  <main class="shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-mark">MP</span>
        <div>
          <strong>MarketPulse</strong>
          <span>行情监控后台</span>
        </div>
      </div>

      <nav class="nav-list" aria-label="后台导航">
        <RouterLink to="/">行情查询</RouterLink>
        <RouterLink to="/watchlist">关注币管理</RouterLink>
        <RouterLink to="/rules">规则管理</RouterLink>
      </nav>

      <div class="api-block">
        <span>API</span>
        <code>{{ market.apiBaseUrl }}</code>
      </div>
    </aside>

    <section class="workspace">
      <header class="page-header">
        <div>
          <h1>{{ title }}</h1>
          <p>{{ subtitle }}</p>
        </div>
        <slot name="actions" />
      </header>

      <p v-if="market.error" class="error-banner">{{ market.error }}</p>

      <slot />
    </section>
  </main>
</template>

<style scoped>
.shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  background: #f5f7f8;
  color: #1b252c;
}

.sidebar {
  min-height: 100vh;
  padding: 24px 18px;
  background: #20262b;
  color: #f4f7f8;
  display: flex;
  flex-direction: column;
  gap: 28px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-mark {
  width: 42px;
  height: 42px;
  border-radius: 8px;
  background: #2fb7a3;
  color: #071413;
  display: grid;
  place-items: center;
  font-weight: 800;
}

.brand strong,
.brand span {
  display: block;
}

.brand span {
  margin-top: 3px;
  color: #b9c4c8;
  font-size: 13px;
}

.nav-list {
  display: grid;
  gap: 6px;
}

.nav-list a {
  color: #dce4e6;
  text-decoration: none;
  padding: 10px 12px;
  border-radius: 6px;
  font-weight: 700;
}

.nav-list a:hover,
.nav-list a.router-link-active {
  background: #303940;
}

.api-block {
  margin-top: auto;
  display: grid;
  gap: 8px;
  color: #b9c4c8;
  font-size: 12px;
}

.api-block code {
  color: #f4f7f8;
  word-break: break-all;
}

.workspace {
  padding: 28px;
  display: grid;
  align-content: start;
  gap: 20px;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

h1,
p {
  margin: 0;
}

h1 {
  font-size: 28px;
}

.page-header p {
  margin-top: 6px;
  color: #667178;
}

.error-banner {
  border: 1px solid #f0b8b1;
  background: #fff1ef;
  color: #9f1d12;
  border-radius: 8px;
  padding: 12px 14px;
}

@media (max-width: 900px) {
  .shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    min-height: auto;
  }

  .page-header {
    align-items: stretch;
    flex-direction: column;
  }
}

@media (max-width: 560px) {
  .workspace {
    padding: 18px;
  }
}
</style>
