<template>
  <div class="h-full flex flex-col overflow-hidden bg-[#f4f6f9] dark:bg-[#0b1120] transition-colors duration-200">
    <!-- Sticky Integrated Top App Header (Futu / Xueqiu Pro Terminal Style) -->
    <header class="bg-white/90 dark:bg-[#0f172a]/90 backdrop-blur-md border-b border-slate-200/80 dark:border-slate-800 shrink-0 z-30" style="padding-top: var(--safe-top);">
      <div class="max-w-[1440px] mx-auto px-2.5 sm:px-4 lg:px-6 h-13 py-2 flex items-center justify-between gap-2">
        <div class="flex items-center gap-2 lg:gap-4 min-w-0 flex-1">
          <!-- Brand -->
          <div class="flex items-center gap-1.5 shrink-0 select-none">
            <span class="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-600 to-indigo-600 text-white inline-flex items-center justify-center text-sm shadow-sm">📈</span>
            <span class="hidden sm:inline-flex items-center font-extrabold text-[15px] tracking-tight text-slate-900 dark:text-slate-100">
              缠论看板
              <span class="ml-1.5 text-[10px] px-1.5 py-0.5 rounded-md bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-300 font-bold border border-blue-100 dark:border-blue-800/60">Pro V3.3</span>
            </span>
          </div>

          <!-- Desktop Inline Primary Navigation (Saves a full row on PC) -->
          <nav class="hidden lg:flex items-center gap-1 bg-slate-100/80 dark:bg-slate-800/70 p-1 rounded-xl border border-slate-200/60 dark:border-slate-700/60 shrink-0">
            <button
              v-for="tb in tabs"
              :key="tb.id"
              @click="activeTab = tb.id"
              :class="[
                'px-3 py-1.5 rounded-lg text-[13px] font-semibold whitespace-nowrap transition-all flex items-center gap-1.5',
                activeTab === tb.id
                  ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-sm'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200',
              ]"
            >
              <span>{{ tb.label }}</span>
              <span
                v-if="tb.badge !== undefined"
                class="text-[10px] px-1.5 rounded-full leading-4 font-mono"
                :class="activeTab === tb.id ? 'bg-blue-50 dark:bg-blue-900/60 text-blue-600 dark:text-blue-300' : 'bg-slate-200/80 dark:bg-slate-700 text-slate-500 dark:text-slate-400'"
              >
                {{ tb.badge }}
              </span>
            </button>
          </nav>

          <!-- Period Toggle -->
          <div class="inline-flex bg-slate-100 dark:bg-slate-800 p-0.5 rounded-lg shrink-0 border border-slate-200/50 dark:border-slate-700/50">
            <button
              @click="changePeriod('m30')"
              :class="['px-2 sm:px-2.5 py-1 text-xs font-bold rounded-md transition whitespace-nowrap', period === 'm30' ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-sm' : 'text-slate-500 dark:text-slate-400']"
            >30分</button>
            <button
              @click="changePeriod('m15')"
              :class="['px-2 sm:px-2.5 py-1 text-xs font-bold rounded-md transition whitespace-nowrap', period === 'm15' ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-sm' : 'text-slate-500 dark:text-slate-400']"
            >15分</button>
          </div>

          <!-- Quick Stock Search -->
          <div class="relative flex-1 min-w-0 max-w-none sm:max-w-[220px]">
            <input
              v-model="quickQuery"
              @input="onQuickSearch"
              @focus="showSearchDrop = true"
              class="w-full h-8 pl-2.5 pr-2 text-xs bg-slate-100/90 dark:bg-slate-800 focus:bg-white dark:focus:bg-slate-900 border border-transparent focus:border-blue-400 rounded-lg outline-none transition"
              placeholder="🔍 查股 代码/拼音"
            />
            <div
              v-if="showSearchDrop && searchHits.length"
              class="absolute left-0 right-0 top-9 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl shadow-xl z-50 max-h-64 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800"
            >
              <button
                v-for="s in searchHits"
                :key="s.code"
                @mousedown.prevent="pickQuickStock(s)"
                class="w-full px-3 py-2 text-left hover:bg-blue-50 dark:hover:bg-slate-800 flex items-center justify-between text-xs"
              >
                <span class="font-bold text-slate-900 dark:text-slate-100">{{ s.name }} <span class="font-mono font-normal text-slate-400">{{ s.code }}</span></span>
                <span class="text-[11px] text-slate-400">{{ s.ind || s.industry }}</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Right Utility Controls -->
        <div class="flex items-center gap-1 sm:gap-1.5 shrink-0">
          <button
            @click="toggleTheme"
            class="w-8 h-8 inline-flex items-center justify-center rounded-lg text-sm bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-amber-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition"
            :title="isDark ? '切换浅色清爽模式' : '切换暗夜盯盘模式'"
          >
            {{ isDark ? '☀️' : '🌙' }}
          </button>
          <button
            @click="toggleAutoRefresh"
            :class="['px-2 h-8 rounded-lg text-xs font-semibold border transition whitespace-nowrap', autoRefresh ? 'bg-emerald-50 dark:bg-emerald-950/50 border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300' : 'bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 text-slate-500']"
            title="交易时段每5秒自动刷新实时价"
          >
            ⏱<span class="hidden sm:inline ml-0.5">{{ autoRefresh ? '5s' : '暂停' }}</span>
          </button>
          <button
            @click="refreshAll(true)"
            :disabled="refreshing"
            class="px-2 h-8 rounded-lg text-xs font-semibold bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 disabled:opacity-50 whitespace-nowrap transition"
          >
            {{ refreshing ? '…' : '↻' }}<span class="hidden sm:inline ml-0.5">{{ refreshing ? '刷新中' : '刷新' }}</span>
          </button>
          <button
            @click="showGuideModal = true"
            class="px-2 h-8 rounded-lg text-xs font-semibold bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 whitespace-nowrap transition"
            title="缠论 V3.1 战法速查"
          >
            📖<span class="hidden sm:inline ml-0.5">战法</span>
          </button>
        </div>
      </div>
    </header>

    <!-- Main Scrollable Content -->
    <main class="flex-1 overflow-y-auto">
      <div class="max-w-[1440px] mx-auto px-2.5 sm:px-4 lg:px-6 pt-3 pb-24 lg:pb-8 space-y-3 sm:space-y-4">
        <!-- Unified Market Ribbon (Thermometer + 5 Indices in one cohesive card) -->
        <section class="bg-white dark:bg-[#0f172a] rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark overflow-hidden">
          <!-- Thermometer Strip -->
          <div
            v-if="thermo.text"
            class="px-3.5 py-2 text-[11px] sm:text-xs font-semibold border-b border-slate-100 dark:border-slate-800 flex items-center justify-between gap-2 flex-wrap leading-relaxed"
            :class="thermo.level === 'green' ? 'bg-emerald-50/70 dark:bg-emerald-950/30 text-emerald-800 dark:text-emerald-300' : thermo.level === 'yellow' ? 'bg-amber-50/70 dark:bg-amber-950/30 text-amber-800 dark:text-amber-300' : 'bg-rose-50/70 dark:bg-rose-950/30 text-rose-800 dark:text-rose-300'"
          >
            <div class="flex items-center gap-2 min-w-0">
              <span
                class="w-2 h-2 rounded-full shrink-0"
                :class="thermo.level === 'green' ? 'bg-emerald-500' : thermo.level === 'yellow' ? 'bg-amber-500' : 'bg-rose-500'"
              ></span>
              <span>{{ thermo.text }}</span>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <span v-if="marketMood.est_limit_up || marketMood.est_limit_down" class="inline-flex items-center gap-1.5 text-[10px] sm:text-[11px] font-semibold px-2 py-0.5 rounded-full bg-white/70 dark:bg-slate-900/50 border border-current/15 num-tabular">
                <span class="text-up">涨停 ~{{ marketMood.est_limit_up }}</span>
                <span class="opacity-40">·</span>
                <span class="text-down">跌停 ~{{ marketMood.est_limit_down }}</span>
              </span>
              <span v-if="lastUpdated" class="text-[10px] sm:text-[11px] font-normal opacity-75 num-tabular shrink-0">更新 {{ lastUpdated }}</span>
            </div>
          </div>

          <!-- 5-Index Strip -->
          <div class="flex overflow-x-auto snap-x no-scrollbar divide-x divide-slate-100 dark:divide-slate-800 lg:grid lg:grid-cols-5">
            <button
              v-for="ix in indices"
              :key="ix.symbol"
              @click="openIndexKline(ix)"
              class="min-w-[172px] shrink-0 snap-start lg:min-w-0 px-3.5 py-2.5 text-left hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition flex flex-col gap-1 group"
            >
              <div class="flex items-baseline justify-between gap-1.5 min-w-0">
                <div class="flex items-center gap-1.5 min-w-0">
                  <span class="text-[12px] sm:text-[13px] font-bold text-slate-900 dark:text-slate-100 group-hover:text-blue-600 dark:group-hover:text-blue-400 transition whitespace-nowrap">{{ ix.name }}</span>
                  <span
                    v-if="ix.pos_label"
                    class="text-[10px] px-1.5 py-0.5 rounded font-semibold whitespace-nowrap border"
                    :class="String(ix.pos_label).includes('之上') ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800' : String(ix.pos_label).includes('之下') ? 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800' : 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700'"
                  >
                    {{ String(ix.pos_label).replace(/\s*[（(].*?[）)]/g, '') }}
                  </span>
                </div>
                <span class="text-[15px] sm:text-[16px] font-bold whitespace-nowrap num-tabular" :class="ix.pct_chg >= 0 ? 'text-up' : 'text-down'">
                  {{ ix.price ? ix.price : '--' }}
                </span>
              </div>
              <div class="flex items-center justify-between gap-1 min-w-0 text-[10px] sm:text-[11px] text-slate-500 dark:text-slate-400 num-tabular">
                <div class="truncate">
                  <span v-if="ix.zg">[{{ ix.zd }}~{{ ix.zg }}]</span><span v-if="ix.ret_2d !== undefined && ix.ret_2d !== null">·2日<span :class="ix.ret_2d >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(ix.ret_2d) }}</span></span><span v-if="ix.bottom_div">·✨底背</span><span v-else-if="ix.top_div">·⚠️顶背</span>
                </div>
                <span class="font-bold whitespace-nowrap shrink-0" :class="ix.pct_chg >= 0 ? 'text-up' : 'text-down'">
                  {{ fmtPct(ix.pct_chg) }}
                </span>
              </div>
            </button>
          </div>
        </section>

        <!-- TAB 1: HOLDINGS -->
        <section v-if="activeTab === 'holdings'" class="space-y-3">
          <!-- 4-Card Portfolio Financial Cockpit -->
          <div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5 sm:gap-3">
            <div class="bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark flex flex-col justify-between">
              <div class="text-[11px] font-medium text-slate-500 dark:text-slate-400">总持仓市值</div>
              <div class="text-lg sm:text-xl font-extrabold text-slate-900 dark:text-slate-100 num-tabular mt-1">
                ¥{{ Math.round(holdingStats.marketValue).toLocaleString() }}
              </div>
              <div class="text-[11px] text-slate-400 num-tabular mt-1 truncate">
                {{ holdings.length }} 只标的 · 成本 ¥{{ Math.round(holdingStats.costValue).toLocaleString() }}
              </div>
            </div>

            <div class="bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark flex flex-col justify-between">
              <div class="text-[11px] font-medium text-slate-500 dark:text-slate-400">累计浮盈亏</div>
              <div class="text-lg sm:text-xl font-extrabold num-tabular mt-1" :class="holdingTotalPnl >= 0 ? 'text-up' : 'text-down'">
                {{ holdingTotalPnl >= 0 ? '+¥' : '-¥' }}{{ Math.abs(holdingTotalPnl).toFixed(2) }}
              </div>
              <div class="text-[11px] num-tabular mt-1" :class="holdingStats.totalPnlPct >= 0 ? 'text-up' : 'text-down'">
                总收益率 {{ fmtPct(holdingStats.totalPnlPct) }}
              </div>
            </div>

            <div class="bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark flex flex-col justify-between">
              <div class="text-[11px] font-medium text-slate-500 dark:text-slate-400">今日预估盈亏</div>
              <div class="text-lg sm:text-xl font-extrabold num-tabular mt-1" :class="holdingStats.todayPnl >= 0 ? 'text-up' : 'text-down'">
                {{ holdingStats.todayPnl >= 0 ? '+¥' : '-¥' }}{{ Math.abs(holdingStats.todayPnl).toFixed(2) }}
              </div>
              <div class="text-[11px] text-slate-400 num-tabular mt-1">
                涨 <span class="text-up font-bold">{{ holdingStats.upCount }}</span> / 跌 <span class="text-down font-bold">{{ holdingStats.downCount }}</span>
                <span v-if="holdingStats.todaySoldCount > 0" class="ml-1.5">
                  · 含今日卖出 <span :class="holdingStats.todaySoldPnl >= 0 ? 'text-up font-semibold' : 'text-down font-semibold'">{{ holdingStats.todaySoldPnl >= 0 ? '+¥' : '-¥' }}{{ Math.abs(holdingStats.todaySoldPnl).toFixed(2) }}</span>
                </span>
              </div>
            </div>

            <div class="bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark flex flex-col justify-between gap-2">
              <div class="flex items-center justify-between gap-1">
                <span class="text-[11px] font-medium text-slate-500 dark:text-slate-400">风控雷达</span>
                <div class="flex items-center gap-1.5 text-[11px] font-mono font-bold">
                  <span class="text-rose-600 dark:text-rose-400" title="高危/卖点">🔴{{ holdingStats.dangerCount }}</span>
                  <span class="text-amber-600 dark:text-amber-400" title="警戒/观察">🟡{{ holdingStats.warnCount }}</span>
                  <span class="text-emerald-600 dark:text-emerald-400" title="安全持股">🟢{{ holdingStats.safeCount }}</span>
                </div>
              </div>
              <button
                @click="runAiHoldings"
                :disabled="!holdings.length"
                class="w-full py-2 px-3 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 text-white text-xs font-bold hover:opacity-95 active:scale-[0.99] disabled:opacity-40 transition shadow-sm whitespace-nowrap"
              >
                🤖 AI 诊断全部持仓
              </button>
            </div>
          </div>

          <!-- Clean Single-Line Holdings Toolbar -->
          <div class="bg-white dark:bg-[#0f172a] rounded-2xl px-3.5 py-2.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark space-y-2 sm:space-y-0">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2 min-w-0">
                <button
                  @click="openHoldingModal()"
                  class="px-3.5 h-8 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 shadow-sm transition whitespace-nowrap shrink-0"
                >
                  + 添加持仓
                </button>
                <span
                  v-if="sectorConcentration.top"
                  :title="sectorConcentration.detail"
                  :class="[
                    'hidden sm:inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg border cursor-help whitespace-nowrap',
                    sectorConcentration.warn
                      ? 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800 font-semibold'
                      : 'bg-slate-50 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 border-slate-200/80 dark:border-slate-700',
                  ]"
                >
                  <template v-if="sectorConcentration.warn">
                    ⚠️ 板块集中：{{ sectorConcentration.top.ind }} {{ sectorConcentration.top.count }}只 ({{ sectorConcentration.top.pct }}%)，注意同涨同跌
                  </template>
                  <template v-else>
                    📊 行业均衡（最大：{{ sectorConcentration.top.ind }} {{ sectorConcentration.top.pct }}%）
                  </template>
                </span>
              </div>
              <div class="flex items-center gap-2 text-xs shrink-0">
                <span class="text-slate-400 hidden sm:inline">排序</span>
                <select v-model="holdingSort" class="border border-slate-200 dark:border-slate-700 rounded-lg px-2.5 py-1 h-8 text-xs bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 outline-none">
                  <option value="risk">风险紧急优先</option>
                  <option value="pnl">按浮盈从高到低</option>
                  <option value="pct">按今日涨跌</option>
                  <option value="order">按添加顺序</option>
                </select>
              </div>
            </div>
            <div
              v-if="sectorConcentration.top"
              :class="[
                'sm:hidden flex items-center gap-1.5 text-[11px] px-2.5 py-1.5 rounded-lg border truncate',
                sectorConcentration.warn
                  ? 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800 font-semibold'
                  : 'bg-slate-50 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 border-slate-200/80 dark:border-slate-700',
              ]"
            >
              <template v-if="sectorConcentration.warn">
                ⚠️ 板块集中：{{ sectorConcentration.top.ind }} {{ sectorConcentration.top.count }}只({{ sectorConcentration.top.pct }}%) · 注意同涨同跌
              </template>
              <template v-else>
                📊 行业均衡（最大：{{ sectorConcentration.top.ind }} {{ sectorConcentration.top.pct }}%）
              </template>
            </div>
          </div>

          <div v-if="!holdings.length" class="bg-white dark:bg-[#0f172a] rounded-2xl p-12 text-center text-slate-400 border border-slate-200/80 dark:border-slate-800 shadow-card text-sm">
            暂无持仓，点击上方「+ 添加持仓」录入，或去「🔔 盯盘」页导入数据。
          </div>

          <!-- Desktop Table -->
          <div v-else class="hidden lg:block bg-white dark:bg-[#0f172a] rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark overflow-x-auto">
            <table class="w-full text-left border-collapse text-xs">
              <thead>
                <tr class="bg-slate-50/90 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 border-b border-slate-200/80 dark:border-slate-800 whitespace-nowrap">
                  <th class="py-3 px-3.5 font-semibold">#</th>
                  <th class="py-3 px-3.5 font-semibold">股票</th>
                  <th class="py-3 px-3.5 font-semibold">当前信号（卖点 / 买点）</th>
                  <th class="py-3 px-3.5 text-center font-semibold">
                    <span class="inline-flex items-center justify-center gap-1">
                      评分
                      <button type="button" @click.stop="showScoreRuleModal = true" title="点击查看 V3.5 全天候平滑 100 分制打分规则（结构20+趋势26+平滑动量34+弹性板块20）" class="w-4 h-4 rounded-full bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-blue-600 hover:text-white text-[10px] font-bold inline-flex items-center justify-center transition-colors">!</button>
                    </span>
                  </th>
                  <th class="py-3 px-3.5 text-right font-semibold">现价 / 涨跌</th>
                  <th class="py-3 px-3.5 text-right font-semibold">成本 / 浮盈</th>
                  <th class="py-3 px-3.5 text-right font-semibold">成交额(亿)</th>
                  <th class="py-3 px-3.5 text-right font-semibold">中枢区间</th>
                  <th class="py-3 px-3.5 text-right font-semibold">防守止损位</th>
                  <th class="py-3 px-3.5 text-left font-semibold sticky right-0 z-20 bg-slate-50/95 dark:bg-slate-800 shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]">操作</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 dark:divide-slate-800/80">
                <tr
                  v-for="(h, idx) in holdingRows"
                  :key="h.code"
                  @click="openStockKline(h, holdingRows)"
                  class="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 border-l-4 cursor-pointer transition-colors"
                  :class="h.sig?.sell_level === 'danger' ? 'border-l-[#dc2626] bg-[#fffbfb] dark:bg-rose-950/15' : h.sig?.sell_level === 'warn' ? 'border-l-[#d97706] bg-[#fffdf5] dark:bg-amber-950/15' : h.sig?.sell_level === 'safe' ? 'border-l-[#059669] bg-white dark:bg-transparent' : 'border-l-transparent bg-white dark:bg-transparent'"
                >
                  <td class="py-3 px-3.5 num-tabular text-slate-400">{{ idx + 1 }}</td>
                  <td class="py-3 px-3.5 whitespace-nowrap">
                    <div class="flex items-center gap-1.5">
                      <span class="font-bold text-[13px] text-slate-900 dark:text-slate-100">{{ h.name }}</span>
                      <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(h.code).cls]">{{ getBoardTag(h.code).label }}</span>
                      <span v-if="h.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">{{ h.industry }}</span>
                    </div>
                    <div class="text-[11px] num-tabular text-slate-400 mt-0.5">{{ h.code }}<span v-if="h.shares"> · {{ h.shares }}股</span></div>
                  </td>
                  <td class="py-2.5 px-3 max-w-[300px]">
                    <div class="flex items-center gap-1 flex-wrap">
                      <span v-if="h.sig?.sell_badge" :class="['px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap', sellBadgeClass(h.sig.sell_level)]">
                        {{ h.sig.sell_badge }}
                      </span>
                      <span v-if="h.sig?.buy_type" :class="['px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap', buyTagClass(h.sig.buy_type)]">
                        {{ h.sig.buy_type }}·{{ h.sig.buy_strength }}
                      </span>
                      <span v-if="h.sig?.daily_tag" :class="['px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap border font-semibold', (h.sig.daily_tag.includes('顶背驰') || h.sig.daily_tag.includes('破位')) ? 'bg-[#fef2f2] text-[#dc2626] border-[#fecaca] font-bold' : 'bg-[#f0fdf4] text-[#15803d] border-[#bbf7d0]']">{{ h.sig.daily_tag }}</span>
                      <span v-if="h.sig?.sector_chan_tag" :class="['px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap', sectorTagClass(h.sig.sector_chan_tag)]">{{ h.sig.sector_chan_tag }}</span>
                      <span v-if="h.sig?.trail_info?.trail_triggered" class="px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap bg-[#dc2626] text-white font-bold animate-pulse" :title="`已从建仓峰值 ${h.sig.trail_info.peak_px} 回撤 ${h.sig.trail_info.dd_pct}%，触发 5% 移动止盈线 (${h.sig.trail_info.trail_stop_px})`">🔴 触发5%止盈·破{{ h.sig.trail_info.trail_stop_px.toFixed(2) }}</span>
                      <span v-else-if="h.sig?.trail_info?.trail_stop_px" class="px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap bg-rose-50 text-rose-700 border border-rose-200 font-bold" :title="`建仓最高 ${h.sig.trail_info.peak_px} (+${h.sig.trail_info.peak_pct}%)，当前回撤 ${h.sig.trail_info.dd_pct}%，跌破 ${h.sig.trail_info.trail_stop_px.toFixed(2)} 触发移动止盈`">🚀 浮盈≥8%·止盈 {{ h.sig.trail_info.trail_stop_px.toFixed(2) }}</span>
                      <span v-else-if="h.sig?.trail_info?.be_triggered" class="px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap bg-[#dc2626] text-white font-bold" :title="`曾浮盈 +${h.sig.trail_info.peak_pct}%，现已跌破保本线 ${h.sig.trail_info.be_stop_px.toFixed(2)}`">🔴 触发保本止盈·破{{ h.sig.trail_info.be_stop_px.toFixed(2) }}</span>
                      <span v-else-if="h.cost_price > 0 && (h.pnlPct >= 3 || h.sig?.trail_info?.be_stop_px)" class="px-2 py-0.5 rounded-md text-[11px] whitespace-nowrap bg-teal-50 text-teal-700 border border-teal-200 font-bold" :title="`已达 +3% 短线保本触发线，建议将止损位上移至成本+0.5% (${(h.sig?.trail_info?.be_stop_px || h.cost_price * 1.005).toFixed(2)})`">🛡️ 浮盈≥3%·保本 {{ (h.sig?.trail_info?.be_stop_px || h.cost_price * 1.005).toFixed(2) }}</span>
                      <span v-for="wt in (h.sig?.warn_tags || [])" :key="wt" class="px-1.5 py-0.5 rounded-md text-[11px] whitespace-nowrap bg-[#fff7ed] text-[#c2410c] border border-[#fed7aa] font-semibold">⚠️{{ wt }}</span>
                    </div>
                  </td>
                  <td class="py-3 px-3.5 text-center">
                    <span v-if="h.score" :title="h.scoreDetail || ''" :class="['inline-flex items-center justify-center min-w-[34px] h-[22px] px-2 rounded-full text-xs whitespace-nowrap cursor-help num-tabular', scoreBadgeClass(h.score)]">{{ h.score }}</span>
                    <span v-else class="text-slate-300 dark:text-slate-600">--</span>
                  </td>
                  <td class="py-3 px-3.5 text-right num-tabular">
                    <div class="font-bold text-[13px]" :class="h.pct >= 0 ? 'text-up' : 'text-down'">{{ h.price ? h.price.toFixed(2) : '--' }}</div>
                    <div class="text-[11px]" :class="h.pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(h.pct) }}</div>
                  </td>
                  <td class="py-3 px-3.5 text-right num-tabular">
                    <div class="font-semibold text-slate-700 dark:text-slate-200">{{ h.cost_price ? h.cost_price.toFixed(3) : '--' }}</div>
                    <div class="text-[11px] font-bold" :class="h.pnlPct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(h.pnlPct) }}</div>
                  </td>
                  <td class="py-3 px-3.5 text-right num-tabular text-xs text-slate-600 dark:text-slate-300 whitespace-nowrap">
                    {{ h.amount_yi ? `${h.amount_yi} 亿` : '--' }}
                  </td>
                  <td class="py-3 px-3.5 text-right num-tabular text-xs text-blue-600 dark:text-blue-400 whitespace-nowrap">
                    {{ h.sig?.zhongshu?.zg ? `${h.sig.zhongshu.zd.toFixed(2)} ~ ${h.sig.zhongshu.zg.toFixed(2)}` : '--' }}
                  </td>
                  <td class="py-3 px-3.5 text-right num-tabular text-xs font-semibold whitespace-nowrap" :class="h.sig?.trail_info?.trail_stop_px ? 'text-rose-600 dark:text-rose-400' : (h.cost_price > 0 && (h.pnlPct >= 3 || h.sig?.trail_info?.be_stop_px)) ? 'text-teal-700 dark:text-teal-400' : 'text-amber-700 dark:text-amber-400'">
                    {{ h.sig?.stop_loss_px ? Number(h.sig.stop_loss_px).toFixed(2) : '--' }}
                  </td>
                  <td
                    class="py-3 px-3.5 text-left whitespace-nowrap space-x-1 sticky right-0 z-10 shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]"
                    :class="h.sig?.sell_level === 'danger' ? 'bg-[#fffbfb] dark:bg-[#19121a]' : h.sig?.sell_level === 'warn' ? 'bg-[#fffdf5] dark:bg-[#191713]' : 'bg-white dark:bg-[#0f172a]'"
                    @click.stop
                  >
                    <button @click="openStockKline(h, holdingRows)" class="px-2.5 py-1 rounded-lg bg-blue-600 text-white font-semibold hover:bg-blue-700 transition">📊 K线</button>
                    <button @click="openSellModal(h)" class="px-2.5 py-1 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 font-semibold hover:bg-slate-50 dark:hover:bg-slate-700 transition">💰 卖出</button>
                    <button @click="openHoldingModal(h)" class="px-2.5 py-1 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 transition">✏️ 成本</button>
                    <button @click="removeHolding(h.code)" class="px-2.5 py-1 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-rose-600 hover:border-rose-200 transition">删除</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Mobile Cards -->
          <div v-if="holdings.length" class="lg:hidden grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div
              v-for="(h, idx) in holdingRows"
              :key="h.code"
              @click="openStockKline(h, holdingRows)"
              class="bg-white rounded-xl p-3 border border-[#e2e8f0] border-l-4 space-y-2 active:bg-slate-50"
              :class="h.sig?.sell_level === 'danger' ? 'border-l-[#dc2626] bg-[#fffbfb]' : h.sig?.sell_level === 'warn' ? 'border-l-[#d97706] bg-[#fffdf5]' : h.sig?.sell_level === 'safe' ? 'border-l-[#059669]' : 'border-l-slate-300'"
            >
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-1 flex-wrap">
                    <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 font-bold">{{ idx + 1 }}</span>
                    <span class="font-bold text-[14px] text-slate-900">{{ h.name }}</span>
                    <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(h.code).cls]">{{ getBoardTag(h.code).label }}</span>
                    <span v-if="h.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ h.industry }}</span>
                    <span v-if="h.score" :class="['text-[10px] px-1.5 py-0.5 rounded-full whitespace-nowrap shrink-0', scoreBadgeClass(h.score)]">{{ h.score }}分</span>
                  </div>
                  <div class="text-[11px] text-slate-500 mt-1 font-mono flex items-center gap-x-2 flex-wrap">
                    <span>{{ h.code }}</span>
                    <span v-if="h.cost_price">成本 {{ h.cost_price.toFixed(3) }}</span>
                    <span v-if="h.shares">{{ h.shares }}股</span>
                    <span v-if="h.amount_yi">额 {{ h.amount_yi }}亿</span>
                  </div>
                </div>
                <div class="text-right font-mono shrink-0">
                  <div class="text-[15px] font-bold leading-tight" :class="h.pct >= 0 ? 'text-up' : 'text-down'">{{ h.price ? h.price.toFixed(2) : '--' }}</div>
                  <div class="text-[11px]" :class="h.pct >= 0 ? 'text-up' : 'text-down'">日 {{ fmtPct(h.pct) }}</div>
                  <div class="text-[11px] font-bold" :class="h.pnlPct >= 0 ? 'text-up' : 'text-down'">浮 {{ fmtPct(h.pnlPct) }}</div>
                </div>
              </div>
              <div class="flex items-center gap-1 flex-wrap text-[11px]">
                <span v-if="h.sig?.sell_badge" :class="['px-1.5 py-0.5 rounded', sellBadgeClass(h.sig.sell_level)]">{{ h.sig.sell_badge }}</span>
                <span v-if="h.sig?.buy_type" :class="['px-1.5 py-0.5 rounded', buyTagClass(h.sig.buy_type)]">{{ h.sig.buy_type }}·{{ h.sig.buy_strength }}</span>
                <span v-if="h.sig?.daily_tag" :class="['px-1.5 py-0.5 rounded border font-semibold', (h.sig.daily_tag.includes('顶背驰') || h.sig.daily_tag.includes('破位')) ? 'bg-[#fef2f2] text-[#dc2626] border-[#fecaca] font-bold' : 'bg-[#f0fdf4] text-[#15803d] border-[#bbf7d0]']">{{ h.sig.daily_tag }}</span>
                <span v-if="h.sig?.sector_chan_tag" :class="['px-1.5 py-0.5 rounded', sectorTagClass(h.sig.sector_chan_tag)]">{{ h.sig.sector_chan_tag }}</span>
                <span v-if="h.sig?.trail_info?.trail_triggered" class="px-1.5 py-0.5 rounded bg-[#dc2626] text-white font-bold">🔴 触发5%止盈·破{{ h.sig.trail_info.trail_stop_px.toFixed(2) }}</span>
                <span v-else-if="h.sig?.trail_info?.trail_stop_px" class="px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-bold">🚀 止盈 {{ h.sig.trail_info.trail_stop_px.toFixed(2) }}</span>
                <span v-else-if="h.sig?.trail_info?.be_triggered" class="px-1.5 py-0.5 rounded bg-[#dc2626] text-white font-bold">🔴 破保本 {{ h.sig.trail_info.be_stop_px.toFixed(2) }}</span>
                <span v-else-if="h.cost_price > 0 && (h.pnlPct >= 3 || h.sig?.trail_info?.be_stop_px)" class="px-1.5 py-0.5 rounded bg-teal-50 text-teal-700 border border-teal-200 font-bold">🛡️ 保本 {{ (h.sig?.trail_info?.be_stop_px || h.cost_price * 1.005).toFixed(2) }}</span>
                <span v-for="wt in (h.sig?.warn_tags || [])" :key="wt" class="px-1.5 py-0.5 rounded bg-[#fff7ed] text-[#c2410c] border border-[#fed7aa] font-semibold">⚠️{{ wt }}</span>
              </div>
              <div class="flex items-center justify-between gap-2 text-[11px] font-mono text-slate-500 bg-[#f8fafc] rounded-lg px-2.5 py-1.5">
                <span>中枢 <strong class="text-[#2563eb]">{{ h.sig?.zhongshu?.zg ? `${h.sig.zhongshu.zd.toFixed(2)}~${h.sig.zhongshu.zg.toFixed(2)}` : '--' }}</strong></span>
                <span>{{ h.sig?.trail_info?.trail_stop_px ? '移动止盈' : (h.cost_price > 0 && (h.pnlPct >= 3 || h.sig?.trail_info?.be_stop_px)) ? '保本止损' : '止损' }} <strong :class="h.sig?.trail_info?.trail_stop_px ? 'text-rose-600' : (h.cost_price > 0 && (h.pnlPct >= 3 || h.sig?.trail_info?.be_stop_px)) ? 'text-teal-700' : 'text-[#b45309]'">{{ h.sig?.stop_loss_px ? Number(h.sig.stop_loss_px).toFixed(2) : '--' }}</strong></span>
              </div>
              <div class="pt-1 flex items-center gap-1.5" @click.stop>
                <button @click="openStockKline(h, holdingRows)" class="flex-1 py-1.5 rounded-lg bg-[#2563eb] text-white text-xs font-semibold">📊 K线</button>
                <button @click="openSellModal(h)" class="flex-1 py-1.5 rounded-lg bg-white border border-[#e2e8f0] text-slate-700 text-xs font-semibold">💰 卖出</button>
                <button @click="openHoldingModal(h)" class="px-2.5 py-1.5 rounded-lg bg-white border border-[#e2e8f0] text-slate-700 text-xs">✏️ 成本</button>
                <button @click="removeHolding(h.code)" class="px-2.5 py-1.5 rounded-lg bg-white border border-red-200 text-red-600 text-xs">删</button>
              </div>
            </div>
          </div>
        </section>

        <!-- TAB 2: WATCHLIST -->
        <section v-if="activeTab === 'watchlist'" class="space-y-2.5 sm:space-y-3 pb-6">
          <div class="bg-white rounded-xl p-2.5 border border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div class="flex items-center gap-1.5 relative w-full sm:w-auto">
              <input
                v-model="watchAddQuery"
                @input="onWatchAddSearch"
                @focus="showWatchDrop = true"
                class="flex-1 sm:flex-none sm:w-44 h-8 px-2.5 text-xs border border-slate-300 rounded-lg outline-none focus:border-blue-500"
                placeholder="代码/名称/拼音(如shzk)"
              />
              <button @click="confirmWatchAdd" class="px-3 h-8 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 whitespace-nowrap shrink-0">+ 加观察</button>
              <div
                v-if="showWatchDrop && watchAddHits.length"
                class="absolute left-0 top-9 w-full sm:w-64 bg-white border border-slate-200 rounded-xl shadow-xl z-50 max-h-56 overflow-y-auto divide-y divide-slate-100"
              >
                <button
                  v-for="s in watchAddHits"
                  :key="s.code"
                  @mousedown.prevent="pickWatchAdd(s)"
                  class="w-full px-3 py-2 text-left hover:bg-blue-50 flex items-center justify-between text-xs"
                >
                  <span class="font-bold text-slate-900">{{ s.name }} <span class="font-mono font-normal text-slate-400">{{ s.code }}</span></span>
                  <span class="text-[11px] text-slate-400">{{ s.ind || s.industry }}</span>
                </button>
              </div>
            </div>

            <div class="flex items-center justify-between sm:justify-end gap-1.5 flex-wrap text-xs pt-1 sm:pt-0 border-t sm:border-t-0 border-slate-100">
              <label class="inline-flex items-center gap-1 cursor-pointer font-semibold text-slate-700 whitespace-nowrap">
                <input type="checkbox" v-model="watchResonance" class="accent-blue-600" />
                <span>多级别共振</span>
              </label>
              <select v-model="watchBoard" class="border border-slate-200 rounded-lg px-2 py-1 text-xs bg-white">
                <option value="all">全部板块</option>
                <option value="no_kc">剔除科创</option>
                <option value="zb">只看主板</option>
                <option value="cy">只看创业</option>
                <option value="kc">只看科创</option>
              </select>
              <input v-model="watchKeyword" class="flex-1 min-w-[80px] sm:flex-none sm:w-28 border border-slate-200 rounded-lg px-2 py-1 text-xs" placeholder="筛选..." />
            </div>
          </div>

          <!-- 7 Watchlist Signal Pills -->
          <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
            <button
              v-for="p in watchPills"
              :key="p.id"
              @click="watchPill = p.id"
              :class="[
                'px-3 py-1.5 rounded-full text-xs font-bold whitespace-nowrap border transition',
                watchPill === p.id ? 'bg-blue-50 border-blue-500 text-blue-700' : 'bg-white border-slate-200 text-slate-600',
              ]"
            >
              {{ p.label }} ({{ p.count }})
            </button>
          </div>

          <div v-if="!filteredWatchRows.length" class="bg-white rounded-xl p-10 text-center text-slate-400 border border-slate-200 text-sm">
            当前筛选条件下暂无观察池标的（可切到「全部」查看全部 {{ watchlist.length }} 只）。
          </div>

          <!-- Desktop Table -->
          <div v-else class="hidden lg:block bg-white rounded-xl border border-slate-200 overflow-x-auto">
            <table class="w-full text-left border-collapse text-xs">
              <thead>
                <tr class="bg-[#f8fafc] text-[#64748b] border-b border-[#e2e8f0] whitespace-nowrap">
                  <th class="py-2.5 px-3">#</th>
                  <th class="py-2.5 px-3">股票</th>
                  <th class="py-2.5 px-3">买点与共振信号</th>
                  <th class="py-2.5 px-3 text-center">
                    <span class="inline-flex items-center justify-center gap-1">
                      评分
                      <button type="button" @click.stop="showScoreRuleModal = true" title="点击查看 V3.5 全天候平滑 100 分制打分规则（结构20+趋势26+平滑动量34+弹性板块20）" class="w-4 h-4 rounded-full bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-blue-600 hover:text-white text-[10px] font-bold inline-flex items-center justify-center transition-colors">!</button>
                    </span>
                  </th>
                  <th class="py-2.5 px-3 text-right">现价 / 涨跌</th>
                  <th class="py-2.5 px-3 text-right">成交额(亿)</th>
                  <th class="py-2.5 px-3 text-right">中枢区间</th>
                  <th class="py-2.5 px-3 text-right">防守止损位</th>
                  <th class="py-2.5 px-3 text-left sticky right-0 z-20 bg-[#f8fafc] shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]">操作</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                <tr v-for="(w, idx) in filteredWatchRows" :key="w.code" @click="openStockKline(w, filteredWatchRows)" class="hover:bg-slate-50/80 cursor-pointer">
                  <td class="py-2.5 px-3 font-mono text-slate-400">{{ idx + 1 }}</td>
                  <td class="py-2.5 px-3 whitespace-nowrap">
                    <div class="flex items-center gap-1">
                      <span class="font-bold text-[13px] text-slate-900">{{ w.name }}</span>
                      <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(w.code).cls]">{{ getBoardTag(w.code).label }}</span>
                      <span v-if="w.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ w.industry }}</span>
                    </div>
                    <div class="text-[11px] font-mono text-slate-400">{{ w.code }}</div>
                  </td>
                  <td class="py-2.5 px-3 max-w-[300px]">
                    <div class="flex items-center gap-1 flex-wrap">
                      <span v-if="w.sig?.buy_type" :class="['px-2 py-0.5 rounded text-[11px] whitespace-nowrap', buyTagClass(w.sig.buy_type)]">{{ w.sig.buy_type }}·{{ w.sig.buy_strength }}</span>
                      <span v-else-if="w.sig?.sell_badge" :class="['px-2 py-0.5 rounded text-[11px] whitespace-nowrap', sellBadgeClass(w.sig.sell_level)]">{{ watchStatusLabel(w.sig.sell_badge) }}</span>
                      <span v-if="w.sig?.daily_tag" :class="['px-2 py-0.5 rounded text-[11px] whitespace-nowrap border font-semibold', (w.sig.daily_tag.includes('顶背驰') || w.sig.daily_tag.includes('破位')) ? 'bg-[#fef2f2] text-[#dc2626] border-[#fecaca] font-bold' : 'bg-[#f0fdf4] text-[#15803d] border-[#bbf7d0]']">{{ w.sig.daily_tag }}</span>
                      <span v-if="w.sig?.sector_chan_tag" :class="['px-2 py-0.5 rounded text-[11px] whitespace-nowrap', sectorTagClass(w.sig.sector_chan_tag)]">{{ w.sig.sector_chan_tag }}</span>
                      <span v-for="wt in (w.sig?.warn_tags || [])" :key="wt" class="px-1.5 py-0.5 rounded text-[11px] whitespace-nowrap bg-[#fff7ed] text-[#c2410c] border border-[#fed7aa] font-semibold">⚠️{{ wt }}</span>
                    </div>
                  </td>
                  <td class="py-2.5 px-3 text-center">
                    <span v-if="w.score" :title="w.scoreDetail || ''" :class="['inline-flex items-center justify-center min-w-[34px] h-[22px] px-2 rounded-full text-xs whitespace-nowrap cursor-help', scoreBadgeClass(w.score)]">{{ w.score }}</span>
                    <span v-else class="text-slate-300">--</span>
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono">
                    <div class="font-bold text-[13px]" :class="w.pct >= 0 ? 'text-up' : 'text-down'">{{ w.price ? w.price.toFixed(2) : '--' }}</div>
                    <div class="text-[11px]" :class="w.pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(w.pct) }}</div>
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono text-xs text-slate-700 whitespace-nowrap">
                    {{ w.amount_yi ? `${w.amount_yi} 亿` : '--' }}
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono text-xs text-[#2563eb] whitespace-nowrap">
                    {{ w.sig?.zhongshu?.zg ? `${w.sig.zhongshu.zd.toFixed(2)} ~ ${w.sig.zhongshu.zg.toFixed(2)}` : '--' }}
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono text-xs font-semibold text-[#b45309] whitespace-nowrap">
                    {{ w.sig?.stop_loss_px || '--' }}
                  </td>
                  <td class="py-2.5 px-3 text-left whitespace-nowrap space-x-1 sticky right-0 z-10 bg-white shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]" @click.stop>
                    <button @click="openStockKline(w, filteredWatchRows)" class="px-2.5 py-1 rounded-md bg-[#2563eb] text-white font-semibold hover:bg-[#1d4ed8]">📊 K线</button>
                    <button
                      @click="openHoldingModal({ ...w, cost_price: w.price, shares: 1000 })"
                      :class="['px-2.5 py-1 rounded-md border font-semibold transition', holdingCodeSet.has(w.code) ? 'bg-blue-50 border-blue-200 text-blue-700' : 'bg-white border-[#e2e8f0] text-slate-700 hover:bg-slate-50']"
                    >{{ holdingCodeSet.has(w.code) ? '✓ 已持仓' : '+ 买入' }}</button>
                    <button @click="removeWatch(w.code)" class="px-2.5 py-1 rounded-md bg-white border border-[#e2e8f0] text-slate-600 hover:text-red-600 hover:border-red-200">删除</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Mobile Cards -->
          <div v-if="filteredWatchRows.length" class="lg:hidden grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div v-for="(w, idx) in filteredWatchRows" :key="w.code" @click="openStockKline(w, filteredWatchRows)" class="bg-white rounded-xl p-3 border border-[#e2e8f0] space-y-2 active:bg-slate-50">
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-1 flex-wrap">
                    <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 font-bold">{{ idx + 1 }}</span>
                    <span class="font-bold text-[14px] text-slate-900">{{ w.name }}</span>
                    <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(w.code).cls]">{{ getBoardTag(w.code).label }}</span>
                    <span v-if="w.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ w.industry }}</span>
                    <span v-if="w.score" :class="['text-[10px] px-1.5 py-0.5 rounded-full whitespace-nowrap shrink-0', scoreBadgeClass(w.score)]">{{ w.score }}分</span>
                  </div>
                  <div class="text-[11px] text-slate-400 mt-1 font-mono">{{ w.code }} · 额 {{ w.amount_yi || '--' }}亿</div>
                </div>
                <div class="text-right font-mono shrink-0">
                  <div class="text-[15px] font-bold leading-tight" :class="w.pct >= 0 ? 'text-up' : 'text-down'">{{ w.price ? w.price.toFixed(2) : '--' }}</div>
                  <div class="text-[11px]" :class="w.pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(w.pct) }}</div>
                </div>
              </div>
              <div class="flex items-center gap-1 flex-wrap text-[11px]">
                <span v-if="w.sig?.buy_type" :class="['px-1.5 py-0.5 rounded', buyTagClass(w.sig.buy_type)]">{{ w.sig.buy_type }}·{{ w.sig.buy_strength }}</span>
                <span v-if="w.sig?.daily_tag" :class="['px-1.5 py-0.5 rounded border font-semibold', (w.sig.daily_tag.includes('顶背驰') || w.sig.daily_tag.includes('破位')) ? 'bg-[#fef2f2] text-[#dc2626] border-[#fecaca] font-bold' : 'bg-[#f0fdf4] text-[#15803d] border-[#bbf7d0]']">{{ w.sig.daily_tag }}</span>
                <span v-if="w.sig?.sector_chan_tag" :class="['px-1.5 py-0.5 rounded', sectorTagClass(w.sig.sector_chan_tag)]">{{ w.sig.sector_chan_tag }}</span>
                <span v-for="wt in (w.sig?.warn_tags || [])" :key="wt" class="px-1.5 py-0.5 rounded bg-[#fff7ed] text-[#c2410c] border border-[#fed7aa] font-semibold">⚠️{{ wt }}</span>
                <span v-if="!w.sig?.buy_type && w.sig?.sell_badge" :class="['px-1.5 py-0.5 rounded', sellBadgeClass(w.sig.sell_level)]">{{ watchStatusLabel(w.sig.sell_badge) }}</span>
              </div>
              <div class="flex items-center justify-between gap-2 text-[11px] font-mono text-slate-500 bg-[#f8fafc] rounded-lg px-2.5 py-1.5">
                <span>中枢 <strong class="text-[#2563eb]">{{ w.sig?.zhongshu?.zg ? `${w.sig.zhongshu.zd.toFixed(2)}~${w.sig.zhongshu.zg.toFixed(2)}` : '--' }}</strong></span>
                <span>止损 <strong class="text-[#b45309]">{{ w.sig?.stop_loss_px || '--' }}</strong></span>
              </div>
              <div class="pt-1 flex items-center gap-1.5" @click.stop>
                <button @click="openStockKline(w, filteredWatchRows)" class="flex-1 py-1.5 rounded-lg bg-[#2563eb] text-white text-xs font-semibold">📊 K线</button>
                <button
                  @click="openHoldingModal({ ...w, cost_price: w.price, shares: 1000 })"
                  :class="['flex-1 py-1.5 rounded-lg border text-xs font-semibold', holdingCodeSet.has(w.code) ? 'bg-blue-50 border-blue-200 text-blue-700' : 'bg-white border-[#e2e8f0] text-slate-700']"
                >{{ holdingCodeSet.has(w.code) ? '✓ 已持仓' : '+ 买入' }}</button>
                <button @click="removeWatch(w.code)" class="px-3 py-1.5 rounded-lg bg-white border border-red-200 text-red-600 text-xs">删</button>
              </div>
            </div>
          </div>
        </section>

        <!-- TAB 3: SCREENER -->
        <section v-if="activeTab === 'screener'" class="space-y-3 pb-6">
          <div class="bg-white rounded-xl p-3 border border-[#e2e8f0] flex items-center justify-between gap-2 flex-wrap">
            <div class="flex items-center gap-2 flex-wrap">
              <select v-model="screenBoard" class="border border-[#e2e8f0] rounded-lg px-2 py-1.5 text-xs bg-white">
                <option value="all">全部板块</option>
                <option value="no_kc">剔除科创</option>
                <option value="zb">只看主板</option>
                <option value="cy">只看创业</option>
                <option value="kc">只看科创</option>
              </select>
              <input v-model="screenKeyword" class="hidden sm:inline-block w-36 border border-[#e2e8f0] rounded-lg px-2.5 py-1.5 text-xs bg-white" placeholder="搜索代码/名称/行业" />
              <label class="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700 cursor-pointer">
                <input type="checkbox" v-model="strictDaily" class="accent-blue-600" />
                <span>多级别共振</span>
              </label>
              <button
                @click="runScreener"
                :disabled="screening"
                class="px-4 py-1.5 rounded-lg bg-[#2563eb] text-white text-xs font-bold hover:bg-[#1d4ed8] disabled:opacity-50"
              >
                {{ screening ? `扫描中 (${screenProgressPct}%)` : '🚀 一键选股' }}
              </button>
              <button
                @click="captureTodaySnapshot"
                class="px-2.5 py-1.5 rounded-lg bg-white border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-50"
                title="保存今日 ≥80 分选股快照，用于未来持续追踪真实胜率"
              >
                📸 存快照
              </button>
              <button
                @click="toggleSnapshotPanel"
                :class="['px-2.5 py-1.5 rounded-lg border text-xs font-bold transition', showSnapPanel ? 'bg-indigo-600 border-indigo-600 text-white' : 'bg-white border-indigo-200 text-indigo-700 hover:bg-indigo-50']"
              >
                📈 历史快照追踪
              </button>
            </div>
            <div class="text-xs text-slate-500">{{ screenScopeText || '全市场行业缠论初筛 → 达标板块下全量个股买点扫描' }}</div>
          </div>

          <!-- Daily Snapshot Forward Tracker Panel -->
          <div v-if="showSnapPanel" class="bg-white dark:bg-[#0f172a] rounded-xl p-3.5 border border-indigo-200 dark:border-indigo-900/60 space-y-2.5">
            <div class="flex items-center justify-between gap-2 flex-wrap">
              <div>
                <h3 class="text-xs font-bold text-slate-800 dark:text-slate-100">📈 V3.5 高分选股·实盘样本外自动追踪（每日 15:08 自动快照）</h3>
                <p class="text-[11px] text-slate-400">零成本验证高分标的在未来真实行情里的涨跌表现</p>
              </div>
              <div class="flex flex-wrap items-center gap-1.5 text-[11px] sm:text-xs num-tabular">
                <span class="px-2 py-1 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 font-bold whitespace-nowrap">
                  ≥85分({{ snapSummary.top_85.n }}只)：胜率 {{ snapSummary.top_85.win_rate }}% · 均 {{ fmtPct(snapSummary.top_85.avg_pnl) }}
                </span>
                <span class="px-2 py-1 rounded-lg bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 font-bold whitespace-nowrap">
                  ≥80分({{ snapSummary.all_80.n }}只)：胜率 {{ snapSummary.all_80.win_rate }}% · 均 {{ fmtPct(snapSummary.all_80.avg_pnl) }}
                </span>
              </div>
            </div>
            <div v-if="snapLoading" class="text-xs text-slate-400 py-4 text-center">正在拉取快照标的实时行情...</div>
            <div v-else-if="!snapItems.length" class="text-xs text-slate-400 py-4 text-center">暂无历史快照，点上方「📸 存快照」立即记录今天的高分选股（工作日 15:08 也会自动存）。</div>
            <template v-else>
              <!-- Desktop Table -->
              <div class="hidden sm:block max-h-60 overflow-y-auto border border-slate-100 dark:border-slate-800 rounded-lg">
                <table class="w-full text-left border-collapse text-xs num-tabular">
                  <thead class="sticky top-0 bg-slate-50 dark:bg-slate-800 text-slate-500 whitespace-nowrap">
                    <tr>
                      <th class="py-1.5 px-2.5">快照日期</th>
                      <th class="py-1.5 px-2.5">股票</th>
                      <th class="py-1.5 px-2.5">买点 / 评分</th>
                      <th class="py-1.5 px-2.5 text-right">入池价</th>
                      <th class="py-1.5 px-2.5 text-right">现价</th>
                      <th class="py-1.5 px-2.5 text-right">追踪涨跌</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                    <tr v-for="it in snapItems" :key="`${it.snap_date}_${it.code}`" @click="openStockKline({ code: it.code, name: it.name, industry: it.industry })" class="hover:bg-slate-50 dark:hover:bg-slate-800/50 cursor-pointer whitespace-nowrap">
                      <td class="py-1.5 px-2.5 text-slate-500">{{ it.snap_date }}</td>
                      <td class="py-1.5 px-2.5 font-bold text-slate-800 dark:text-slate-100">{{ it.name }} <span class="font-normal text-slate-400">{{ it.code }}</span></td>
                      <td class="py-1.5 px-2.5"><span class="text-blue-600 font-semibold">{{ it.buy_type }}</span> · <span class="font-bold">{{ it.score }}分</span></td>
                      <td class="py-1.5 px-2.5 text-right">{{ Number(it.entry_price).toFixed(2) }}</td>
                      <td class="py-1.5 px-2.5 text-right">{{ it.cur_price ? Number(it.cur_price).toFixed(2) : '--' }}</td>
                      <td class="py-1.5 px-2.5 text-right font-bold" :class="it.pnl_pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(it.pnl_pct) }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <!-- Mobile Cards -->
              <div class="sm:hidden max-h-72 overflow-y-auto border border-slate-100 dark:border-slate-800 rounded-xl divide-y divide-slate-100 dark:divide-slate-800">
                <div
                  v-for="it in snapItems"
                  :key="`m_${it.snap_date}_${it.code}`"
                  @click="openStockKline({ code: it.code, name: it.name, industry: it.industry })"
                  class="px-3 py-2.5 active:bg-slate-50 dark:active:bg-slate-800/60 cursor-pointer space-y-1.5"
                >
                  <div class="flex items-center justify-between gap-2">
                    <div class="flex items-center gap-1.5 min-w-0">
                      <span class="font-bold text-[13px] text-slate-900 dark:text-slate-100 truncate">{{ it.name }}</span>
                      <span class="text-[11px] text-slate-400 num-tabular shrink-0">{{ it.code }}</span>
                      <span class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-blue-50 dark:bg-blue-950/50 text-blue-700 dark:text-blue-300 border border-blue-200/80 dark:border-blue-800 whitespace-nowrap shrink-0">
                        {{ it.buy_type }} · {{ it.score }}分
                      </span>
                    </div>
                    <span class="text-[14px] font-extrabold num-tabular shrink-0" :class="it.pnl_pct >= 0 ? 'text-up' : 'text-down'">
                      {{ fmtPct(it.pnl_pct) }}
                    </span>
                  </div>
                  <div class="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400 num-tabular">
                    <span>入池 <b class="text-slate-700 dark:text-slate-200">{{ Number(it.entry_price).toFixed(2) }}</b> → 现价 <b class="text-slate-700 dark:text-slate-200">{{ it.cur_price ? Number(it.cur_price).toFixed(2) : '--' }}</b></span>
                    <span class="text-slate-400">{{ it.snap_date }}</span>
                  </div>
                </div>
              </div>
            </template>
          </div>

          <!-- Visual Progress Bar (Matches chan-chrome-ext #screenProgress) -->
          <div v-if="screening" class="bg-white rounded-xl p-3 border border-[#2563eb] space-y-1.5">
            <div class="flex items-center justify-between text-xs">
              <span class="text-slate-700 font-medium">{{ screenProgressMsg || '正在并发扫描...' }}</span>
              <strong class="text-[#2563eb] font-mono">{{ screenProgressPct }}%</strong>
            </div>
            <div class="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
              <div class="h-full bg-[#2563eb] transition-all duration-200" :style="{ width: `${screenProgressPct}%` }"></div>
            </div>
          </div>

          <!-- 7 Screener Filter Pills -->
          <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
            <button
              v-for="f in screenFilters"
              :key="f.id"
              @click="screenFilter = f.id"
              :class="[
                'px-3 py-1.5 rounded-full text-xs font-bold whitespace-nowrap border transition',
                screenFilter === f.id ? 'bg-blue-50 border-blue-500 text-blue-700' : 'bg-white border-slate-200 text-slate-600',
              ]"
            >
              {{ f.label }} ({{ f.count }})
            </button>
          </div>

          <div v-if="!filteredScreenRows.length" class="bg-white rounded-xl p-10 text-center text-slate-400 border border-slate-200 text-sm">
            {{ screening ? '正在并发扫描全市场缠论结构，请稍候...' : '点击「🚀 一键选股」开始实时扫描 V3.3 高胜率买点' }}
          </div>

          <!-- Desktop Table -->
          <div v-else class="hidden lg:block bg-white rounded-xl border border-slate-200 overflow-x-auto">
            <table class="w-full text-left border-collapse text-xs">
              <thead>
                <tr class="bg-[#f8fafc] text-[#64748b] border-b border-[#e2e8f0] whitespace-nowrap">
                  <th class="py-2.5 px-3">#</th>
                  <th class="py-2.5 px-3">股票</th>
                  <th class="py-2.5 px-3">买点与共振</th>
                  <th class="py-2.5 px-3 text-center">
                    <span class="inline-flex items-center justify-center gap-1">
                      评分
                      <button type="button" @click.stop="showScoreRuleModal = true" title="点击查看 V3.5 全天候平滑 100 分制打分规则（结构20+趋势26+平滑动量34+弹性板块20）" class="w-4 h-4 rounded-full bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-blue-600 hover:text-white text-[10px] font-bold inline-flex items-center justify-center transition-colors">!</button>
                    </span>
                  </th>
                  <th class="py-2.5 px-3 text-right">现价 / 涨跌</th>
                  <th class="py-2.5 px-3 text-right">成交额(亿)</th>
                  <th class="py-2.5 px-3 text-right">中枢区间</th>
                  <th class="py-2.5 px-3 text-right">防守止损位</th>
                  <th class="py-2.5 px-3 text-left sticky right-0 z-20 bg-[#f8fafc] shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]">操作</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                <tr v-for="(s, idx) in filteredScreenRows" :key="s.code" @click="openStockKline({ ...s, industry: s.ind || s.industry }, filteredScreenRows)" class="hover:bg-slate-50/80 cursor-pointer">
                  <td class="py-2.5 px-3 font-mono text-slate-400">{{ idx + 1 }}</td>
                  <td class="py-2.5 px-3 whitespace-nowrap">
                    <div class="flex items-center gap-1">
                      <span class="font-bold text-[13px] text-slate-900">{{ s.name }}</span>
                      <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(s.code).cls]">{{ getBoardTag(s.code).label }}</span>
                      <span v-if="s.ind || s.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ s.ind || s.industry }}</span>
                    </div>
                    <div class="text-[11px] font-mono text-slate-400">{{ s.code }}</div>
                  </td>
                  <td class="py-2.5 px-3 max-w-[300px]">
                    <div class="flex items-center gap-1 flex-wrap">
                      <span :class="['px-2 py-0.5 rounded text-[11px] whitespace-nowrap', buyTagClass(s.buy_type)]">{{ s.buy_type }}·{{ s.buy_strength }}</span>
                      <span v-if="s.daily_tag" class="px-2 py-0.5 rounded text-[11px] whitespace-nowrap bg-[#f0fdf4] text-[#15803d] border border-[#bbf7d0] font-semibold">{{ s.daily_tag }}</span>
                      <span v-if="s.sector_chan_tag" :class="['px-2 py-0.5 rounded text-[11px] whitespace-nowrap', sectorTagClass(s.sector_chan_tag)]">{{ s.sector_chan_tag }}</span>
                      <span v-for="wt in (s.warn_tags || [])" :key="wt" class="px-1.5 py-0.5 rounded text-[11px] whitespace-nowrap bg-[#fff7ed] text-[#c2410c] border border-[#fed7aa] font-semibold">⚠️{{ wt }}</span>
                    </div>
                  </td>
                  <td class="py-2.5 px-3 text-center">
                    <span :title="s.score_detail || ''" :class="['inline-flex items-center justify-center min-w-[34px] h-[22px] px-2 rounded-full text-xs whitespace-nowrap cursor-help', scoreBadgeClass(s.tech_score)]">{{ s.tech_score }}</span>
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono">
                    <div class="font-bold text-[13px]" :class="s.pct_chg >= 0 ? 'text-up' : 'text-down'">{{ s.price?.toFixed(2) }}</div>
                    <div class="text-[11px]" :class="s.pct_chg >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(s.pct_chg) }}</div>
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono text-xs text-slate-700 whitespace-nowrap">
                    {{ s.amount_yi ? `${s.amount_yi} 亿` : '--' }}
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono text-xs text-[#2563eb] whitespace-nowrap">
                    {{ s.zg && s.zd ? `${Number(s.zd).toFixed(2)} ~ ${Number(s.zg).toFixed(2)}` : '--' }}
                  </td>
                  <td class="py-2.5 px-3 text-right font-mono text-xs font-semibold text-[#b45309] whitespace-nowrap">
                    {{ s.stop_loss_px || '--' }}
                  </td>
                  <td class="py-2.5 px-3 text-left whitespace-nowrap space-x-1 sticky right-0 z-10 bg-white shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]" @click.stop>
                    <button @click="openStockKline({ ...s, industry: s.ind || s.industry }, filteredScreenRows)" class="px-2.5 py-1 rounded-md bg-[#2563eb] text-white font-semibold hover:bg-[#1d4ed8]">📊 K线</button>
                    <button
                      @click="!watchCodeSet.has(s.code) && addWatchItem({ code: s.code, name: s.name, industry: s.ind || s.industry || '' })"
                      :class="['px-2.5 py-1 rounded-md border font-semibold transition', watchCodeSet.has(s.code) ? 'bg-amber-50 border-amber-200 text-amber-700 cursor-default' : 'bg-white border-[#e2e8f0] text-slate-700 hover:bg-slate-50']"
                    >{{ watchCodeSet.has(s.code) ? '✓ 已观察' : '⭐ 观察' }}</button>
                    <button
                      @click="openHoldingModal({ code: s.code, name: s.name, industry: s.ind || s.industry || '', cost_price: s.price, shares: 1000 })"
                      :class="['px-2.5 py-1 rounded-md border font-semibold transition', holdingCodeSet.has(s.code) ? 'bg-blue-50 border-blue-200 text-blue-700' : 'bg-white border-[#e2e8f0] text-slate-700 hover:bg-slate-50']"
                    >{{ holdingCodeSet.has(s.code) ? '✓ 已持仓' : '+ 持仓' }}</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Mobile Cards -->
          <div v-if="filteredScreenRows.length" class="lg:hidden grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div v-for="(s, idx) in filteredScreenRows" :key="s.code" @click="openStockKline({ ...s, industry: s.ind || s.industry }, filteredScreenRows)" class="bg-white rounded-xl p-3 border border-[#e2e8f0] space-y-2 active:bg-slate-50">
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-1 flex-wrap">
                    <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 font-bold">{{ idx + 1 }}</span>
                    <span class="font-bold text-[14px] text-slate-900">{{ s.name }}</span>
                    <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(s.code).cls]">{{ getBoardTag(s.code).label }}</span>
                    <span v-if="s.ind || s.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ s.ind || s.industry }}</span>
                    <span :class="['text-[10px] px-1.5 py-0.5 rounded-full whitespace-nowrap shrink-0', scoreBadgeClass(s.tech_score)]">{{ s.tech_score }}分</span>
                  </div>
                  <div class="text-[11px] text-slate-400 mt-1 font-mono">{{ s.code }} · 额 {{ s.amount_yi || '--' }}亿</div>
                </div>
                <div class="text-right font-mono shrink-0">
                  <div class="text-[15px] font-bold leading-tight" :class="s.pct_chg >= 0 ? 'text-up' : 'text-down'">{{ s.price?.toFixed(2) }}</div>
                  <div class="text-[11px]" :class="s.pct_chg >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(s.pct_chg) }}</div>
                </div>
              </div>
              <div class="flex items-center gap-1 flex-wrap text-[11px]">
                <span :class="['px-1.5 py-0.5 rounded', buyTagClass(s.buy_type)]">{{ s.buy_type }}·{{ s.buy_strength }}</span>
                <span v-if="s.daily_tag" class="px-1.5 py-0.5 rounded bg-[#f0fdf4] text-[#15803d] border border-[#bbf7d0] font-semibold">{{ s.daily_tag }}</span>
                <span v-if="s.sector_chan_tag" :class="['px-1.5 py-0.5 rounded', sectorTagClass(s.sector_chan_tag)]">{{ s.sector_chan_tag }}</span>
                <span v-for="wt in (s.warn_tags || [])" :key="wt" class="px-1.5 py-0.5 rounded bg-[#fff7ed] text-[#c2410c] border border-[#fed7aa] font-semibold">⚠️{{ wt }}</span>
              </div>
              <div class="flex items-center justify-between gap-2 text-[11px] font-mono text-slate-500 bg-[#f8fafc] rounded-lg px-2.5 py-1.5">
                <span>中枢 <strong class="text-[#2563eb]">{{ s.zg && s.zd ? `${Number(s.zd).toFixed(2)}~${Number(s.zg).toFixed(2)}` : '--' }}</strong></span>
                <span>止损 <strong class="text-[#b45309]">{{ s.stop_loss_px || '--' }}</strong></span>
              </div>
              <div class="pt-1 flex items-center gap-1.5" @click.stop>
                <button @click="openStockKline({ ...s, industry: s.ind || s.industry }, filteredScreenRows)" class="flex-1 py-1.5 rounded-lg bg-[#2563eb] text-white text-xs font-semibold">📊 K线</button>
                <button
                  @click="!watchCodeSet.has(s.code) && addWatchItem({ code: s.code, name: s.name, industry: s.ind || s.industry || '' })"
                  :class="['flex-1 py-1.5 rounded-lg border text-xs font-semibold', watchCodeSet.has(s.code) ? 'bg-amber-50 border-amber-200 text-amber-700' : 'bg-white border-[#e2e8f0] text-slate-700']"
                >{{ watchCodeSet.has(s.code) ? '✓ 已观察' : '⭐ 观察' }}</button>
                <button
                  @click="openHoldingModal({ code: s.code, name: s.name, industry: s.ind || s.industry || '', cost_price: s.price, shares: 1000 })"
                  :class="['flex-1 py-1.5 rounded-lg border text-xs font-semibold', holdingCodeSet.has(s.code) ? 'bg-blue-50 border-blue-200 text-blue-700' : 'bg-white border-[#e2e8f0] text-slate-700']"
                >{{ holdingCodeSet.has(s.code) ? '✓ 已持仓' : '+ 持仓' }}</button>
              </div>
            </div>
          </div>
        </section>

        <!-- TAB 4: JOURNAL -->
        <JournalPanel
          v-if="activeTab === 'journal'"
          :trades="trades"
          :dark="isDark"
          @save-trade="handleSaveTrade"
          @delete-trade="handleDeleteTrade"
          @open-kline="openTradeKline"
          @ai-journal="runAiJournal"
        />

        <!-- TAB 5: ALERTS & CLOUD SETTINGS -->
        <AlertPanel
          v-if="activeTab === 'alerts'"
          :alert-config="alertConfig"
          :ai-config="aiConfig"
          :logs="alertLogs"
          :can-install-pwa="Boolean(deferredPwaPrompt)"
          @updated-config="(c) => (alertConfig = c)"
          @updated-ai-config="(c) => (aiConfig = c)"
          @refresh-logs="reloadAlertLogs"
          @reloaded="loadBootstrap"
          @install-pwa="triggerPwaInstall"
        />
      </div>
    </main>

    <!-- Add/Edit Holding Modal (With Stock Search Autocomplete) -->
    <div v-if="showHoldModal" class="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-[2px] flex items-center justify-center p-4" @click.self="showHoldModal = false">
      <div class="bg-white dark:bg-[#0f172a] border border-slate-200/80 dark:border-slate-800 rounded-2xl w-full max-w-sm p-5 space-y-3.5 shadow-2xl">
        <div class="flex items-center justify-between">
          <h3 class="font-bold text-sm text-slate-900 dark:text-slate-100">保存持仓</h3>
          <button @click="showHoldModal = false" class="text-slate-400 hover:text-slate-600 text-lg leading-none">×</button>
        </div>
        <div class="space-y-2.5 text-xs">
          <div class="relative">
            <label class="text-slate-500 dark:text-slate-400 block mb-1">股票代码 / 名称 / 拼音 *</label>
            <input
              v-model="holdForm.code"
              @input="onHoldModalSearch"
              @focus="showHoldModalDrop = true"
              class="w-full border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 outline-none focus:border-blue-500"
              placeholder="输入 6位代码、名称或拼音首字母"
            />
            <div
              v-if="showHoldModalDrop && holdModalHits.length"
              class="absolute left-0 right-0 top-[62px] bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl shadow-xl z-50 max-h-48 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800"
            >
              <button
                v-for="s in holdModalHits"
                :key="s.code"
                @mousedown.prevent="pickHoldModalStock(s)"
                class="w-full px-3 py-2 text-left hover:bg-blue-50 dark:hover:bg-slate-800 flex items-center justify-between text-xs"
              >
                <span class="font-bold text-slate-900 dark:text-slate-100">{{ s.name }} <span class="font-mono font-normal text-slate-400">{{ s.code }}</span></span>
                <span class="text-[11px] text-slate-400">{{ s.ind || s.industry }}</span>
              </button>
            </div>
          </div>
          <div>
            <label class="text-slate-500 dark:text-slate-400 block mb-1">股票名称</label>
            <input v-model="holdForm.name" class="w-full border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 outline-none focus:border-blue-500" placeholder="自动识别或手动输入" />
          </div>
          <div class="grid grid-cols-2 gap-2.5">
            <div>
              <label class="text-slate-500 dark:text-slate-400 block mb-1">成本价 (元)</label>
              <input v-model.number="holdForm.cost_price" type="number" step="0.001" class="w-full border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 num-tabular outline-none focus:border-blue-500" />
            </div>
            <div>
              <label class="text-slate-500 dark:text-slate-400 block mb-1">持股数 (股)</label>
              <input v-model.number="holdForm.shares" type="number" step="100" class="w-full border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 num-tabular outline-none focus:border-blue-500" />
            </div>
          </div>
        </div>
        <div class="flex justify-end gap-2 pt-1">
          <button @click="showHoldModal = false" class="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-semibold">取消</button>
          <button @click="saveHolding" class="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow-sm transition">保存到云端</button>
        </div>
      </div>
    </div>

    <!-- 1-Click Sell -> Journal Modal (With 4-card live PnL preview & preset reasons) -->
    <div v-if="showSellModal" class="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4" @click.self="showSellModal = false">
      <div class="bg-white rounded-2xl w-full max-w-md p-4 space-y-3 shadow-xl">
        <div class="flex items-center justify-between">
          <h3 class="font-bold text-sm">💰 卖出记账 · {{ sellForm.name }} ({{ sellForm.code }})</h3>
          <button @click="showSellModal = false" class="text-slate-400 text-lg">×</button>
        </div>
        <div class="grid grid-cols-2 gap-2 text-xs">
          <div>
            <label class="text-slate-500 block mb-1">买入价（元）</label>
            <input v-model.number="sellForm.buy_price" type="number" step="0.001" class="w-full border border-slate-300 rounded-lg px-2 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">卖出价（元）</label>
            <input v-model.number="sellForm.sell_price" type="number" step="0.001" class="w-full border border-slate-300 rounded-lg px-2 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">卖出股数</label>
            <input v-model.number="sellForm.shares" type="number" step="100" class="w-full border border-slate-300 rounded-lg px-2 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">卖出信号 / 原因</label>
            <select v-model="sellForm.sell_signal" class="w-full border border-slate-300 rounded-lg px-2 py-1.5 bg-white">
              <option value="顶背驰一卖">顶背驰一卖</option>
              <option value="顶背驰止盈">顶背驰止盈</option>
              <option value="峰值回撤止盈">峰值回撤止盈</option>
              <option value="保本止盈">保本止盈</option>
              <option value="-6%硬止损">-6%硬止损</option>
              <option value="-8%硬止损">-8%硬止损</option>
              <option value="破中枢止损">破中枢止损</option>
              <option value="日线破位止损">日线破位止损</option>
              <option value="3日未盈换股">3日未盈换股</option>
              <option value="手动止盈">手动止盈</option>
              <option value="手动止损">手动止损</option>
              <option value="调仓换股">调仓换股</option>
            </select>
          </div>
          <div>
            <label class="text-slate-500 block mb-1">买入日期</label>
            <input v-model="sellForm.buy_date" type="date" class="w-full border border-slate-300 rounded-lg px-2 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">卖出日期</label>
            <input v-model="sellForm.sell_date" type="date" class="w-full border border-slate-300 rounded-lg px-2 py-1.5" />
          </div>
        </div>
        <div class="grid grid-cols-4 gap-2 bg-[#f8fafc] border border-[#e2e8f0] rounded-lg p-2 text-center font-mono">
          <div><div class="text-[10px] text-slate-400">买入额</div><div class="text-xs font-bold">¥{{ sellPreview.buyAmt }}</div></div>
          <div><div class="text-[10px] text-slate-400">卖出额</div><div class="text-xs font-bold">¥{{ sellPreview.sellAmt }}</div></div>
          <div><div class="text-[10px] text-slate-400">盈亏%</div><div class="text-xs font-bold" :class="sellPreview.pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(sellPreview.pct) }}</div></div>
          <div><div class="text-[10px] text-slate-400">盈亏额</div><div class="text-xs font-bold" :class="sellPreview.pnl >= 0 ? 'text-up' : 'text-down'">¥{{ fmtAmt(sellPreview.pnl) }}</div></div>
        </div>
        <label class="inline-flex items-center gap-1.5 cursor-pointer text-xs">
          <input type="checkbox" v-model="sellClearHolding" class="accent-blue-600" />
          <span>保存后从「我的持仓」扣减/清仓移出</span>
        </label>
        <div class="flex justify-end gap-2">
          <button @click="showSellModal = false" class="px-3 py-1.5 rounded-lg bg-slate-100 text-xs">取消</button>
          <button @click="confirmSell" class="px-4 py-1.5 rounded-lg bg-[#2563eb] text-white text-xs font-bold">💾 保存交易记录</button>
        </div>
      </div>
    </div>

    <!-- Interactive K-Line Modal -->
    <KlineModal
      :visible="klineVisible"
      :stock="klineStock"
      :default-period="period"
      :trade-overlay="klineTrade"
      :all-trades="trades"
      :in-hold="klineStock ? holdingCodeSet.has(klineStock.code) : false"
      :in-watch="klineStock ? watchCodeSet.has(klineStock.code) : false"
      :nav-index="klineNavIdx"
      :nav-total="klineNavList.length"
      :dark="isDark"
      @close="klineVisible = false"
      @nav-step="stepKlineNav"
      @add-holding="(s) => { klineVisible = false; openHoldingModal({ ...s, cost_price: s.price || 0, shares: 1000 }); }"
      @add-watch="addWatchItem"
      @ai-diagnose="runAiStock"
    />

    <!-- AI Analysis Report Modal -->
    <AiReportModal
      :visible="aiModal.visible"
      :title="aiModal.title"
      :loading="aiModal.loading"
      :loading-text="aiModal.loadingText"
      :text="aiModal.text"
      :error="aiModal.error"
      :model="aiModal.model"
      :provider="aiModal.provider"
      :sources="aiModal.sources"
      @close="aiModal.visible = false"
      @retry="retryLastAi"
      @go-settings="() => { aiModal.visible = false; klineVisible = false; activeTab = 'alerts'; }"
    />

    <!-- V3.1 Strategy Guide Modal -->
    <GuideModal :visible="showGuideModal" @close="showGuideModal = false" />

    <!-- Native Mobile Fixed Bottom Navigation Bar (4 Tabs, Hiding PC-Only Alerts) -->
    <nav
      class="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 dark:bg-[#0f172a]/95 backdrop-blur-md border-t border-slate-200/80 dark:border-slate-800 grid grid-cols-4 px-1 pt-1.5"
      style="padding-bottom: max(6px, var(--safe-bottom));"
    >
      <button
        v-for="tb in mobileTabs"
        :key="tb.id"
        @click="activeTab = tb.id"
        class="flex flex-col items-center justify-center gap-0.5 py-1 rounded-xl transition relative"
        :class="activeTab === tb.id ? 'text-blue-600 dark:text-blue-400' : 'text-slate-500 dark:text-slate-400'"
      >
        <span
          class="text-[17px] leading-none px-3 py-1 rounded-full transition"
          :class="activeTab === tb.id ? 'bg-blue-50 dark:bg-blue-950/70' : ''"
        >{{ tb.icon }}</span>
        <span class="text-[10px] font-bold leading-tight">{{ tb.shortLabel }}</span>
        <span
          v-if="tb.badge"
          class="absolute top-0.5 right-[18%] min-w-[16px] h-4 px-1 rounded-full text-[9px] font-bold font-mono inline-flex items-center justify-center"
          :class="activeTab === tb.id ? 'bg-blue-600 text-white' : 'bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300'"
        >{{ tb.badge }}</span>
      </button>
    </nav>

    <!-- V3.3 Score Rule Modal -->
    <div
      v-if="showScoreRuleModal"
      @click.self="showScoreRuleModal = false"
      class="fixed inset-0 z-[100] bg-slate-900/50 backdrop-blur-[1px] flex items-center justify-center p-4"
    >
      <div class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-2xl max-w-md w-full p-5 shadow-2xl text-xs text-slate-700 dark:text-slate-200 space-y-3">
        <div class="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2.5">
          <div class="font-bold text-sm text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
            <span class="w-5 h-5 rounded-full bg-blue-600 text-white text-[11px] inline-flex items-center justify-center">!</span>
            V3.5 全天候平滑评分规则（满分 100 分）
          </div>
          <button @click="showScoreRuleModal = false" class="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-base leading-none px-1">×</button>
        </div>
        <p class="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">
          基于 2,987 只 A 股全天候 21,822 笔交易校准（不含大盘绿灯过滤），连续指标采用平滑插值消除边界抖动，一键选股过滤 70 分以下并按总分严格降序排列。
        </p>
        <div class="space-y-2">
          <div class="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/70">
            <div class="font-bold text-slate-800 dark:text-slate-100">① 买点结构与日线（最高 20 分）</div>
            <div class="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">三买 12 / 强二买 10（普通二买 6）· 日线中枢之上强共振 +8（中枢内 +4）</div>
          </div>
          <div class="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/70">
            <div class="font-bold text-slate-800 dark:text-slate-100">② 均线与 MACD 趋势（最高 26 分）</div>
            <div class="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">站上MA120 +8（破位-10）· 均线多头 +5 · MACD红柱 +7 · DIF&gt;0 +6</div>
          </div>
          <div class="p-2.5 rounded-lg bg-blue-50/70 dark:bg-blue-950/30 border border-blue-200/70 dark:border-blue-900/50">
            <div class="font-bold text-blue-800 dark:text-blue-300">③ 平滑量价动量与斜率（最高 34 分）</div>
            <div class="text-[11px] text-blue-700/90 dark:text-blue-300/90 mt-0.5">BOLL贴上轨平滑(0~12) · KDJ-J强势平滑(0~10) · 量比倒U(1.4~1.8最佳+6，&gt;2.1天量分歧-2) · 近5日涨幅倒U(3~10%主升斜率最佳+6)</div>
          </div>
          <div class="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/70">
            <div class="font-bold text-slate-800 dark:text-slate-100">④ 弹性、中枢与板块（最高 20 分）</div>
            <div class="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">创业/科创弹性 +8 · 中枢紧凑&lt;5% +4 · 板块三买 +8（板块之上 +4，板块二买 -6，破位/顶背驰 -10）</div>
          </div>
        </div>
        <div class="pt-1 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[11px]">
          <span class="text-slate-500 dark:text-slate-400">全天候实测：<b class="text-rose-600">90+ 王炸</b> · <b class="text-blue-600">85~89 优选</b> · <b class="text-slate-600 dark:text-slate-300">70~84 观察</b></span>
          <button @click="showScoreRuleModal = false" class="px-3 py-1 rounded-lg bg-blue-600 text-white font-semibold hover:bg-blue-700">知道了</button>
        </div>
      </div>
    </div>

    <!-- Toast Notification -->
    <div
      v-if="toastMsg"
      class="fixed bottom-20 lg:bottom-5 right-4 lg:right-5 z-[99] bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 px-4 py-2.5 rounded-xl text-xs font-semibold shadow-xl"
    >
      {{ toastMsg }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, reactive, ref } from 'vue';
import { api, type AiConfig, type AlertConfig, type AlertLog, type Holding, type TradeRecord, type WatchItem } from './services/api';
import { DEFAULT_AI_CONFIG, DEFAULT_ALERT_CONFIG } from './types';
import { buyTagClass, fmtAmt, fmtPct, getBoardTag, isTradingHours, matchBoardFilter, scoreBadgeClass, sectorTagClass, sellBadgeClass, todayStr } from './utils/chan';
import AlertPanel from './components/AlertPanel.vue';
import GuideModal from './components/GuideModal.vue';
import AiReportModal from './components/AiReportModal.vue';

const KlineModal = defineAsyncComponent(() => import('./components/KlineModal.vue'));
const JournalPanel = defineAsyncComponent(() => import('./components/JournalPanel.vue'));

const activeTab = ref<'holdings' | 'watchlist' | 'screener' | 'journal' | 'alerts'>('holdings');
const period = ref<'m30' | 'm15'>('m30');
const autoRefresh = ref(isTradingHours());
const refreshing = ref(false);
const lastUpdated = ref('');
const showGuideModal = ref(false);
const showScoreRuleModal = ref(false);

// Light / Dark Theme Toggle
const isDark = ref(localStorage.getItem('chan_theme') === 'dark');
function applyTheme(dark: boolean) {
  document.documentElement.classList.toggle('dark', dark);
  localStorage.setItem('chan_theme', dark ? 'dark' : 'light');
}
applyTheme(isDark.value);
function toggleTheme() {
  isDark.value = !isDark.value;
  applyTheme(isDark.value);
}

const holdings = ref<Holding[]>([]);
const watchlist = ref<WatchItem[]>([]);
const trades = ref<TradeRecord[]>([]);
const alertConfig = ref<AlertConfig>({ ...DEFAULT_ALERT_CONFIG });
const aiConfig = ref<AiConfig>({ ...DEFAULT_AI_CONFIG });
const alertLogs = ref<AlertLog[]>([]);

// AI Report Modal State & Handlers
const aiModal = reactive({
  visible: false,
  title: '',
  loading: false,
  loadingText: '',
  text: '',
  error: '',
  model: '',
  provider: '',
  sources: [] as Array<{ title: string; url: string }>,
});
let lastAiRunner: (() => Promise<void>) | null = null;

async function executeAiStream(mode: 'holdings' | 'stock' | 'journal', payload: Record<string, unknown>) {
  const res = await api.runAiJob(mode, payload, (msg) => {
    if (!aiModal.text) aiModal.loadingText = msg;
  });
  aiModal.model = res.model;
  aiModal.provider = res.provider;
  aiModal.text = res.text;
  aiModal.sources = res.sources || [];
}

async function runAiHoldings() {
  if (!holdings.value.length) return;
  lastAiRunner = runAiHoldings;
  Object.assign(aiModal, {
    visible: true,
    title: `AI 全部持仓多级别诊断 (${holdings.value.length}只)`,
    loading: true,
    loadingText: 'Python 后端正在聚合全部持仓的 日线 / 30分 / 15分 缠论结构并调用 AI...',
    text: '',
    error: '',
    model: '',
    provider: '',
    sources: [],
  });
  try {
    await executeAiStream('holdings', {});
  } catch (e) {
    aiModal.error = e instanceof Error ? e.message : String(e);
  } finally {
    aiModal.loading = false;
  }
}

async function runAiStock(ctx: { code: string; name: string; industry: string; cost_price: number; livePrice: number; livePct: number; dailyTag: string; sectorTag: string; techScore: number | null }) {
  lastAiRunner = () => runAiStock(ctx);
  Object.assign(aiModal, {
    visible: true,
    title: `AI 深度诊股 · ${ctx.name} (${ctx.code})`,
    loading: true,
    loadingText: `Python 后端正在拉取 ${ctx.name} 多级别结构并调用 AI...`,
    text: '',
    error: '',
    model: '',
    provider: '',
    sources: [],
  });
  try {
    await executeAiStream('stock', {
      code: ctx.code,
      name: ctx.name,
      industry: ctx.industry,
      price: ctx.livePrice,
      today_pct: Number((ctx.livePct || 0).toFixed(2)),
      cost_price: ctx.cost_price || null,
      pnl_pct: ctx.cost_price > 0 && ctx.livePrice > 0 ? Number((((ctx.livePrice - ctx.cost_price) / ctx.cost_price) * 100).toFixed(2)) : null,
      daily_tag: ctx.dailyTag,
      sector_tag: ctx.sectorTag,
      tech_score: ctx.techScore,
      market_thermometer: thermo.text,
    });
  } catch (e) {
    aiModal.error = e instanceof Error ? e.message : String(e);
  } finally {
    aiModal.loading = false;
  }
}

async function runAiJournal(payload: { stats: Record<string, unknown>; trades: TradeRecord[] }) {
  lastAiRunner = () => runAiJournal(payload);
  Object.assign(aiModal, {
    visible: true,
    title: `AI 缠论复盘教练 (${payload.trades.length}笔平仓)`,
    loading: true,
    loadingText: '连接 AI 实时分析你的历史平仓胜率与纪律漏洞...',
    text: '',
    error: '',
    model: '',
    provider: '',
    sources: [],
  });
  try {
    await executeAiStream('journal', payload);
  } catch (e) {
    aiModal.error = e instanceof Error ? e.message : String(e);
  } finally {
    aiModal.loading = false;
  }
}

function retryLastAi() {
  if (lastAiRunner) lastAiRunner();
}

const holdingCodeSet = computed(() => new Set(holdings.value.map((h) => h.code)));
const watchCodeSet = computed(() => new Set(watchlist.value.map((w) => w.code)));

// Live signal cache keyed by code
const signalMap = reactive<Record<string, { sig: any; score: number | null; scoreDetail: string; price: number; prev_close?: number; pct: number; amount_yi: number; ind: string }>>({});
const toastMsg = ref('');
let toastTimer: ReturnType<typeof setTimeout> | null = null;
function showToast(msg: string) {
  toastMsg.value = msg;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toastMsg.value = ''; }, 2400);
}

// Inline quick-add holding state
const holdInline = reactive({ code: '', name: '', industry: '', cost_price: undefined as number | undefined, shares: undefined as number | undefined });
const holdInlineHits = ref<any[]>([]);
const showHoldDrop = ref(false);
async function onHoldInlineSearch() {
  const q = holdInline.code.trim();
  if (!q) { holdInlineHits.value = []; return; }
  const res = await api.searchStocks(q, 8).catch(() => ({ items: [] }));
  holdInlineHits.value = res.items || [];
  showHoldDrop.value = true;
}
function pickHoldInline(s: any) {
  holdInline.code = s.code;
  holdInline.name = s.name;
  holdInline.industry = s.ind || s.industry || '';
  showHoldDrop.value = false;
}
async function submitHoldInline() {
  let code = holdInline.code.trim();
  if (!code) return;
  let name = holdInline.name;
  let industry = holdInline.industry;
  if (!/^\d{6}$/.test(code) || !name) {
    const res = await api.searchStocks(code, 1).catch(() => ({ items: [] }));
    const hit = res.items?.[0];
    if (hit) { code = hit.code; name = hit.name; industry = hit.ind || ''; }
  }
  await api.upsertHolding({ code, name: name || code, industry, cost_price: Number(holdInline.cost_price) || 0, shares: Number(holdInline.shares) || 0 });
  Object.assign(holdInline, { code: '', name: '', industry: '', cost_price: undefined, shares: undefined });
  showToast(`✅ 已添加持仓 ${name || code}`);
  await loadBootstrap();
}
const indices = ref<any[]>([
  { symbol: 'sh000001', name: '上证指数', price: 0, pct_chg: 0 },
  { symbol: 'sz399006', name: '创业板指', price: 0, pct_chg: 0 },
  { symbol: 'sh000688', name: '科创50', price: 0, pct_chg: 0 },
  { symbol: 'sh000300', name: '沪深300', price: 0, pct_chg: 0 },
  { symbol: 'sh000852', name: '中证1000', price: 0, pct_chg: 0 },
]);
const thermo = reactive({ level: 'yellow' as 'green' | 'yellow' | 'red', text: '' });
const marketMood = reactive({ up_pct: 50, est_limit_up: 0, est_limit_down: 0 });
const showSnapPanel = ref(false);
const snapLoading = ref(false);
const snapItems = ref<any[]>([]);
const snapSummary = reactive({
  all_80: { n: 0, win_rate: 0, avg_pnl: 0 },
  top_85: { n: 0, win_rate: 0, avg_pnl: 0 },
});

async function loadSnapshots() {
  snapLoading.value = true;
  try {
    const res = await api.fetchSnapshotTrack();
    if (res?.ok) {
      snapItems.value = res.items || [];
      if (res.summary?.all_80) Object.assign(snapSummary.all_80, res.summary.all_80);
      if (res.summary?.top_85) Object.assign(snapSummary.top_85, res.summary.top_85);
    }
  } catch {} finally {
    snapLoading.value = false;
  }
}

async function toggleSnapshotPanel() {
  showSnapPanel.value = !showSnapPanel.value;
  if (showSnapPanel.value) await loadSnapshots();
}

async function captureTodaySnapshot() {
  try {
    const res = await api.captureSnapshots();
    showToast(res.saved > 0 ? `📸 已保存今日 ${res.saved} 只 ≥80 分选股快照` : '当前暂无 ≥80 分选股结果，请先点一次「一键选股」');
    if (showSnapPanel.value) await loadSnapshots();
  } catch (e) {
    showToast(e instanceof Error ? e.message : '快照保存失败');
  }
}

// Quick stock search
const quickQuery = ref('');
const searchHits = ref<any[]>([]);
const showSearchDrop = ref(false);

async function onQuickSearch() {
  const q = quickQuery.value.trim();
  if (!q) { searchHits.value = []; return; }
  const res = await api.searchStocks(q, 10).catch(() => ({ items: [] }));
  searchHits.value = res.items || [];
  showSearchDrop.value = true;
}

function pickQuickStock(s: any) {
  showSearchDrop.value = false;
  quickQuery.value = '';
  openStockKline({ code: s.code, name: s.name, industry: s.ind || s.industry || '', market: s.market || '' });
}

// Tabs with live badges
const tabs = computed(() => [
  { id: 'holdings' as const, label: '🛡️ 持仓', badge: holdings.value.length },
  { id: 'watchlist' as const, label: '⭐ 自选', badge: watchlist.value.length },
  { id: 'screener' as const, label: '🎯 选股', badge: screenResults.value.length || undefined },
  { id: 'journal' as const, label: '📒 复盘', badge: trades.value.length },
  { id: 'alerts' as const, label: '🔔 盯盘', badge: alertConfig.value.enabled ? 'ON' : undefined },
]);

const mobileTabs = computed(() => [
  { id: 'holdings' as const, icon: '🛡️', shortLabel: '持仓', badge: holdings.value.length || undefined },
  { id: 'watchlist' as const, icon: '⭐', shortLabel: '自选', badge: watchlist.value.length || undefined },
  { id: 'screener' as const, icon: '🎯', shortLabel: '选股', badge: screenResults.value.length || undefined },
  { id: 'journal' as const, icon: '📒', shortLabel: '复盘', badge: trades.value.length || undefined },
]);

// Holdings sorting
const holdingSort = ref<'risk' | 'pnl' | 'pct' | 'order'>('risk');
const RISK_ORDER: Record<string, number> = { danger: 0, warn: 1, neutral: 2, safe: 3 };

const holdingRows = computed(() => {
  const rows = holdings.value.map((h, idx) => {
    const live = signalMap[h.code];
    const price = live?.price || 0;
    const pct = live?.pct || 0;
    const pnlPct = h.cost_price > 0 && price > 0 ? ((price - h.cost_price) / h.cost_price) * 100 : 0;
    return { ...h, industry: h.industry || live?.ind || '', _idx: idx, sig: live?.sig, score: live?.score ?? null, scoreDetail: live?.scoreDetail || '', price, pct, pnlPct, amount_yi: live?.amount_yi || 0 };
  });
  if (holdingSort.value === 'risk') {
    rows.sort((a, b) => (RISK_ORDER[a.sig?.sell_level || 'neutral'] ?? 2) - (RISK_ORDER[b.sig?.sell_level || 'neutral'] ?? 2));
  } else if (holdingSort.value === 'pnl') {
    rows.sort((a, b) => b.pnlPct - a.pnlPct);
  } else if (holdingSort.value === 'pct') {
    rows.sort((a, b) => b.pct - a.pct);
  }
  return rows;
});

const holdingTotalPnl = computed(() =>
  holdingRows.value.reduce((sum, h) => sum + (h.price > 0 && h.cost_price > 0 ? (h.price - h.cost_price) * (h.shares || 0) : 0), 0)
);

const holdingStats = computed(() => {
  const today = todayStr();
  let marketValue = 0;
  let costValue = 0;
  let todayPnl = 0;
  let todaySoldPnl = 0;
  let todaySoldCount = 0;
  let upCount = 0;
  let downCount = 0;
  let dangerCount = 0;
  let warnCount = 0;
  let safeCount = 0;
  for (const h of holdingRows.value) {
    const sh = h.shares || 0;
    const px = h.price || 0;
    const cp = h.cost_price || 0;
    if (px > 0 && sh > 0) {
      marketValue += px * sh;
      const boughtToday = String(h.created_at || '').slice(0, 10) === today && cp > 0;
      const livePrev = Number(signalMap[h.code]?.prev_close || 0);
      const refPx = boughtToday ? cp : (livePrev > 0 ? livePrev : px / (1 + (h.pct || 0) / 100));
      todayPnl += (px - refPx) * sh;
    }
    if (cp > 0 && sh > 0) costValue += cp * sh;
    if (h.pct > 0) upCount++;
    else if (h.pct < 0) downCount++;
    const lv = h.sig?.sell_level;
    if (lv === 'danger') dangerCount++;
    else if (lv === 'warn') warnCount++;
    else if (lv === 'safe') safeCount++;
  }
  for (const t of trades.value) {
    if (String(t.sell_date || '').slice(0, 10) !== today) continue;
    const sh = Number(t.shares) || 0;
    const sp = Number(t.sell_price) || 0;
    if (sh <= 0 || sp <= 0) continue;
    todaySoldCount++;
    if (String(t.buy_date || '').slice(0, 10) === today && Number(t.buy_price) > 0) {
      todaySoldPnl += (sp - Number(t.buy_price)) * sh;
    } else {
      const live = signalMap[t.code];
      if (live && live.price > 0) {
        const prevClose = Number(live.prev_close || 0) > 0 ? Number(live.prev_close) : live.price / (1 + (live.pct || 0) / 100);
        todaySoldPnl += (sp - prevClose) * sh;
      } else {
        todaySoldPnl += Number(t.pnl_amount) || 0;
      }
    }
  }
  todayPnl += todaySoldPnl;
  const totalPnlPct = costValue > 0 ? (holdingTotalPnl.value / costValue) * 100 : 0;
  return { marketValue, costValue, totalPnlPct, todayPnl, todaySoldPnl, todaySoldCount, upCount, downCount, dangerCount, warnCount, safeCount };
});

const sectorConcentration = computed(() => {
  const byInd: Record<string, { count: number; mv: number }> = {};
  let totalMv = 0;
  for (const h of holdingRows.value) {
    const ind = (h.industry || '').trim() || '其他';
    const mv = (h.price || h.cost_price || 0) * (h.shares || 0);
    if (!byInd[ind]) byInd[ind] = { count: 0, mv: 0 };
    byInd[ind].count++;
    byInd[ind].mv += mv;
    totalMv += mv;
  }
  const list = Object.entries(byInd)
    .map(([ind, v]) => ({ ind, count: v.count, pct: totalMv > 0 ? Math.round((v.mv / totalMv) * 100) : Math.round((v.count / Math.max(holdingRows.value.length, 1)) * 100) }))
    .sort((a, b) => b.pct - a.pct || b.count - a.count);
  const top = list[0] || null;
  const warn = Boolean(top && (top.count >= 3 || (top.count >= 2 && top.pct >= 40)));
  const detail = list.map((x) => `${x.ind} ${x.count}只(${x.pct}%)`).join(' · ');
  return { top, warn, detail };
});

// Watchlist quick-add + filters + 7 pills
const watchAddQuery = ref('');
const watchAddHits = ref<any[]>([]);
const showWatchDrop = ref(false);
const watchResonance = ref(false);
const watchBoard = ref('all');
const watchKeyword = ref('');
const watchPill = ref<'high_win' | 'safe_buy' | '三买' | '二买' | '一买' | 'strong' | 'all'>('all');

async function onWatchAddSearch() {
  const q = watchAddQuery.value.trim();
  if (!q) { watchAddHits.value = []; return; }
  const res = await api.searchStocks(q, 8).catch(() => ({ items: [] }));
  watchAddHits.value = res.items || [];
  showWatchDrop.value = true;
}

async function pickWatchAdd(s: any) {
  showWatchDrop.value = false;
  watchAddQuery.value = '';
  await addWatchItem({ code: s.code, name: s.name, industry: s.ind || s.industry || '' });
}

async function confirmWatchAdd() {
  const q = watchAddQuery.value.trim();
  if (!q) return;
  const res = await api.searchStocks(q, 1).catch(() => ({ items: [] }));
  if (res.items?.[0]) {
    await pickWatchAdd(res.items[0]);
  }
}

function watchStatusLabel(badge: string): string {
  if (!badge) return '';
  return badge
    .replace('建议止盈', '勿追高')
    .replace('建议离场', '勿追高')
    .replace('建议止损', '走势破位')
    .replace('趋势持股 · 中枢之上', '多头趋势 · 中枢之上')
    .replace('中枢震荡 · 高抛低吸', '中枢内震荡 · 等待方向');
}

const watchBaseRows = computed(() => {
  const kw = watchKeyword.value.trim().toLowerCase();
  return watchlist.value
    .map((w) => {
      const live = signalMap[w.code];
      return { ...w, industry: w.industry || live?.ind || '', sig: live?.sig, score: live?.score ?? null, scoreDetail: live?.scoreDetail || '', price: live?.price || 0, pct: live?.pct || 0, amount_yi: live?.amount_yi || 0 };
    })
    .filter((w) => matchBoardFilter(w.code, watchBoard.value))
    .filter((w) => !watchResonance.value || (w.sig?.daily_tag !== '日线破位' && w.sig?.daily_tag !== '日线顶背驰'))
    .filter((w) => !kw || w.code.includes(kw) || w.name.toLowerCase().includes(kw) || (w.industry || '').toLowerCase().includes(kw))
    .sort((a, b) => ((b.score || 0) - (a.score || 0)) || ((b.sig?.continuation_score || 0) - (a.sig?.continuation_score || 0)) || (Number(!!b.sig?.high_win_buy) - Number(!!a.sig?.high_win_buy)));
});

const watchPills = computed(() => {
  const list = watchBaseRows.value;
  return [
    { id: 'high_win' as const, label: '🔥 85分以上精选', count: list.filter((w) => (w.score || 0) >= 85).length },
    { id: 'safe_buy' as const, label: '三买/强二买', count: list.filter((w) => w.sig?.buy_type === '三买' || w.sig?.buy_type === '二买').length },
    { id: '三买' as const, label: '三买', count: list.filter((w) => w.sig?.buy_type === '三买').length },
    { id: '二买' as const, label: '强二买', count: list.filter((w) => w.sig?.buy_type === '二买').length },
    { id: 'strong' as const, label: '中枢之上', count: list.filter((w) => w.sig?.zhongshu?.zg && w.price >= w.sig.zhongshu.zg).length },
    { id: 'all' as const, label: '全部', count: list.length },
  ];
});

const filteredWatchRows = computed(() => {
  const list = watchBaseRows.value;
  if (watchPill.value === 'high_win') return list.filter((w) => (w.score || 0) >= 85);
  if (watchPill.value === 'safe_buy') return list.filter((w) => w.sig?.buy_type === '三买' || w.sig?.buy_type === '二买');
  if (watchPill.value === '三买') return list.filter((w) => w.sig?.buy_type === '三买');
  if (watchPill.value === '二买') return list.filter((w) => w.sig?.buy_type === '二买');
  if (watchPill.value === '一买') return list.filter((w) => w.sig?.buy_type === '一买');
  if (watchPill.value === 'strong') return list.filter((w) => w.sig?.zhongshu?.zg && w.price >= w.sig.zhongshu.zg);
  return list;
});

// Screener state + board filter + search + progress bar + 7 pills
const screenBoard = ref('all');
const screenKeyword = ref('');
const strictDaily = ref(false);
const screening = ref(false);
const screenProgressPct = ref(0);
const screenProgressMsg = ref('');
const screenScopeText = ref('');
const screenResults = ref<any[]>([]);
const screenFilter = ref<'highwin' | 'buy23' | 'buy3' | 'buy2' | 'buy1' | 'daily' | 'all'>('all');

const screenBaseRows = computed(() => {
  const kw = screenKeyword.value.trim().toLowerCase();
  return screenResults.value
    .filter((x) => matchBoardFilter(x.code, screenBoard.value))
    .filter((x) => !kw || x.code.includes(kw) || String(x.name || '').toLowerCase().includes(kw) || String(x.ind || x.industry || '').toLowerCase().includes(kw));
});

const screenFilters = computed(() => {
  const list = screenBaseRows.value;
  return [
    { id: 'highwin' as const, label: '🔥 85分以上精选', count: list.filter((x) => (x.tech_score || 0) >= 85).length },
    { id: 'buy3' as const, label: '纯三买', count: list.filter((x) => x.buy_type === '三买').length },
    { id: 'buy2' as const, label: '强二买', count: list.filter((x) => x.buy_type === '二买').length },
    { id: 'daily' as const, label: '日线强共振', count: list.filter((x) => String(x.daily_tag || '').includes('强共振')).length },
    { id: 'all' as const, label: '全部命中', count: list.length },
  ];
});

const filteredScreenRows = computed(() => {
  const list = screenBaseRows.value;
  if (screenFilter.value === 'highwin') return list.filter((x) => (x.tech_score || 0) >= 85);
  if (screenFilter.value === 'buy23') return list.filter((x) => x.buy_type === '三买' || x.buy_type === '二买');
  if (screenFilter.value === 'buy3') return list.filter((x) => x.buy_type === '三买');
  if (screenFilter.value === 'buy2') return list.filter((x) => x.buy_type === '二买');
  if (screenFilter.value === 'buy1') return list.filter((x) => x.buy_type === '一买');
  if (screenFilter.value === 'daily') return list.filter((x) => String(x.daily_tag || '').includes('强共振'));
  return list;
});

async function runScreener() {
  screening.value = true;
  screenProgressPct.value = 5;
  screenProgressMsg.value = '正在启动 Python 后端全市场选股引擎...';
  try {
    const { job_id } = await api.startBackendScreen(period.value, strictDaily.value, 'chan_sectors');
    const deadline = Date.now() + 180_000;
    while (Date.now() < deadline) {
      await new Promise((ok) => setTimeout(ok, 800));
      const st = await api.pollBackendScreen(job_id);
      screenProgressMsg.value = st.msg || 'Python 后端正在扫描...';
      screenProgressPct.value = st.pct || 0;
      if (st.status === 'done') {
        screenResults.value = (st.stocks || []).sort((a: any, b: any) => ((b.tech_score || 0) - (a.tech_score || 0)) || ((b.continuation_score || 0) - (a.continuation_score || 0)) || (Number(!!b.high_win_buy) - Number(!!a.high_win_buy)));
        screenScopeText.value = `${st.scope || '全市场'} · 已扫描 ${st.scanned || 0} 只 · 命中 ${screenResults.value.length} 只${st.updated_at ? ` (${st.updated_at.slice(5)})` : ''}`;
        showToast(`🎯 Python 后端选股完成：命中 ${screenResults.value.length} 只标的`);
        return;
      }
      if (st.status === 'error') {
        throw new Error(st.error || '后端选股失败');
      }
    }
    throw new Error('选股超时，请重试');
  } catch (e) {
    showToast('❌ 选股失败：' + (e instanceof Error ? e.message : String(e)));
  } finally {
    screening.value = false;
  }
}

let warmRetryTimer: ReturnType<typeof setTimeout> | null = null;

async function analyzeCodes(codes: Array<{ code: string; cost_price?: number; industry?: string; buy_date?: string }>) {
  if (!codes.length) return;
  try {
    const res = await api.analyzeBatch(period.value, codes);
    const map = res?.results || {};
    for (const [code, val] of Object.entries(map)) {
      signalMap[code] = val;
    }
    if ((res as any)?.warming) {
      if (warmRetryTimer) clearTimeout(warmRetryTimer);
      warmRetryTimer = setTimeout(() => {
        analyzeCodes(codes);
      }, 2800);
    }
  } catch {}
}

async function refreshMarketHeader() {
  try {
    const ov = await api.fetchMarketOverview(period.value);
    if (Array.isArray(ov?.indices) && ov.indices.length) {
      indices.value = ov.indices.slice(0, 5);
    }
    if (ov?.thermo) {
      thermo.level = ov.thermo.level;
      thermo.text = ov.thermo.text;
    }
    if (ov?.mood) {
      marketMood.up_pct = ov.mood.up_pct ?? 50;
      marketMood.est_limit_up = ov.mood.est_limit_up ?? 0;
      marketMood.est_limit_down = ov.mood.est_limit_down ?? 0;
    }
    if (ov?.updated_at) lastUpdated.value = ov.updated_at;
  } catch {}
}

async function refreshAll(_full = false) {
  if (refreshing.value) return;
  refreshing.value = true;
  try {
    const seen = new Set<string>();
    const allTargets: Array<{ code: string; cost_price?: number; industry?: string; buy_date?: string }> = [];
    for (const h of holdings.value) {
      seen.add(h.code);
      allTargets.push({ code: h.code, cost_price: h.cost_price, industry: h.industry, buy_date: String(h.created_at || '').slice(0, 10) });
    }
    for (const w of watchlist.value) {
      if (!seen.has(w.code)) {
        seen.add(w.code);
        allTargets.push({ code: w.code, industry: w.industry });
      }
    }
    const today = todayStr();
    for (const t of trades.value) {
      if (String(t.sell_date || '').slice(0, 10) === today && !seen.has(t.code)) {
        seen.add(t.code);
        allTargets.push({ code: t.code, industry: t.industry });
      }
    }
    await Promise.all([refreshMarketHeader(), analyzeCodes(allTargets)]);
  } finally {
    refreshing.value = false;
  }
}

async function loadBootstrap() {
  const data = await api.bootstrap();
  holdings.value = data.holdings || [];
  watchlist.value = data.watchlist || [];
  trades.value = data.trades || [];
  period.value = data.period || 'm30';
  alertConfig.value = data.alert_config || { ...DEFAULT_ALERT_CONFIG };
  aiConfig.value = data.ai_config || { ...DEFAULT_AI_CONFIG };
  alertLogs.value = data.alert_logs || [];
  api.fetchLatestScreen(period.value).then((sc) => {
    if (sc && sc.status === 'done' && Array.isArray(sc.stocks) && sc.stocks.length) {
      screenResults.value = sc.stocks;
      screenScopeText.value = `${sc.scope || '全市场'} · 已扫描 ${sc.scanned || 0} 只 · 命中 ${sc.stocks.length} 只${sc.updated_at ? ` (${sc.updated_at.slice(5)})` : ''}`;
    }
  }).catch(() => {});
  await refreshAll(true);
}

async function reloadAlertLogs() {
  const res = await api.fetchAlertLogs();
  alertLogs.value = res.logs || [];
}

async function changePeriod(p: 'm30' | 'm15') {
  if (period.value === p) return;
  period.value = p;
  api.savePeriod(p).catch(() => {});
  await refreshAll(true);
}

// Holding CRUD
const showHoldModal = ref(false);
const holdForm = reactive({ code: '', name: '', industry: '', market: '', cost_price: 0, shares: 1000 });
const holdModalHits = ref<any[]>([]);
const showHoldModalDrop = ref(false);

async function onHoldModalSearch() {
  const q = holdForm.code.trim();
  if (!q) { holdModalHits.value = []; return; }
  const res = await api.searchStocks(q, 8).catch(() => ({ items: [] }));
  holdModalHits.value = res.items || [];
  showHoldModalDrop.value = true;
}

function pickHoldModalStock(s: any) {
  holdForm.code = s.code;
  holdForm.name = s.name;
  holdForm.industry = s.ind || s.industry || '';
  holdForm.market = s.market || '';
  showHoldModalDrop.value = false;
}

function openHoldingModal(h?: Partial<Holding>) {
  holdModalHits.value = [];
  showHoldModalDrop.value = false;
  if (h) {
    Object.assign(holdForm, { code: h.code || '', name: h.name || '', industry: h.industry || '', market: h.market || '', cost_price: h.cost_price || 0, shares: h.shares || 1000 });
  } else {
    Object.assign(holdForm, { code: '', name: '', industry: '', market: '', cost_price: 0, shares: 1000 });
  }
  showHoldModal.value = true;
}

async function saveHolding() {
  let code = holdForm.code.trim();
  if (!code) return;
  if (!/^\d{6}$/.test(code) || !holdForm.name) {
    const res = await api.searchStocks(code, 1).catch(() => ({ items: [] }));
    const hit = res.items?.[0];
    if (hit) {
      code = hit.code;
      holdForm.name = hit.name;
      holdForm.industry = hit.ind || hit.industry || '';
      holdForm.market = hit.market || '';
    }
  }
  await api.upsertHolding({ ...holdForm, code });
  showHoldModal.value = false;
  showToast(`✅ 已保存持仓 ${holdForm.name || code}`);
  await loadBootstrap();
}

async function removeHolding(code: string) {
  await api.deleteHolding(code);
  holdings.value = holdings.value.filter((h) => h.code !== code);
  showToast(`已移除持仓 ${code}`);
}

// Watchlist CRUD
async function addWatchItem(s: { code: string; name: string; industry?: string; market?: string }) {
  await api.upsertWatch({ code: s.code, name: s.name, industry: s.industry || '', market: s.market || '' });
  showToast(`⭐ 已加入观察池 ${s.name || s.code}`);
  await loadBootstrap();
}

async function removeWatch(code: string) {
  await api.deleteWatch(code);
  watchlist.value = watchlist.value.filter((w) => w.code !== code);
  showToast(`已移出观察池 ${code}`);
}

// 1-Click Sell -> Journal
const showSellModal = ref(false);
const sellClearHolding = ref(true);
const sellHoldingRef = ref<Holding | null>(null);
const sellForm = reactive({
  code: '',
  name: '',
  industry: '',
  market: '',
  buy_date: todayStr(),
  sell_date: todayStr(),
  buy_price: 0,
  sell_price: 0,
  shares: 0,
  sell_signal: '',
});

function guessSellReason(sellBadge?: string, dailyTag?: string, pnlPct?: number): string {
  const b = String(sellBadge || '');
  const d = String(dailyTag || '');
  if (b.includes('顶背驰') || d.includes('顶背驰')) return '顶背驰一卖';
  if (b.includes('回撤')) return '峰值回撤止盈';
  if (b.includes('-6%硬止损') || (typeof pnlPct === 'number' && pnlPct <= -5.8)) return '-6%硬止损';
  if (b.includes('硬止损') || (typeof pnlPct === 'number' && pnlPct <= -7.5)) return '-8%硬止损';
  if (b.includes('破') || b.includes('止损')) return '破中枢止损';
  if (d.includes('破位')) return '日线破位止损';
  return (typeof pnlPct === 'number' && pnlPct < 0) ? '手动止损' : '手动止盈';
}

function openSellModal(h: any) {
  sellHoldingRef.value = h;
  Object.assign(sellForm, {
    code: h.code,
    name: h.name,
    industry: h.industry || '',
    market: h.market || '',
    buy_date: (h.created_at || todayStr()).slice(0, 10),
    sell_date: todayStr(),
    buy_price: h.cost_price || 0,
    sell_price: h.price || h.cost_price || 0,
    shares: h.shares || 0,
    sell_signal: guessSellReason(h.sig?.sell_badge, h.sig?.daily_tag, h.pnlPct),
  });
  sellClearHolding.value = true;
  showSellModal.value = true;
}

const sellPreview = computed(() => {
  const bp = Number(sellForm.buy_price) || 0;
  const sp = Number(sellForm.sell_price) || 0;
  const sh = Number(sellForm.shares) || 0;
  return {
    buyAmt: (bp * sh).toFixed(0),
    sellAmt: (sp * sh).toFixed(0),
    pct: bp > 0 ? ((sp - bp) / bp) * 100 : 0,
    pnl: (sp - bp) * sh,
  };
});

async function confirmSell() {
  await api.saveTrade({ ...sellForm });
  if (sellClearHolding.value && sellHoldingRef.value) {
    const rem = Math.max(0, (sellHoldingRef.value.shares || 0) - (sellForm.shares || 0));
    if (rem <= 0) {
      await api.deleteHolding(sellForm.code);
    } else {
      await api.upsertHolding({ ...sellHoldingRef.value, shares: rem });
    }
  }
  showSellModal.value = false;
  showToast(`💰 已记录卖出复盘 ${sellForm.name}`);
  await loadBootstrap();
}

// Trade Journal CRUD
async function handleSaveTrade(t: Partial<TradeRecord>) {
  await api.saveTrade(t);
  showToast(`📒 已保存复盘记录 ${t.name || t.code}`);
  await loadBootstrap();
}

async function handleDeleteTrade(id: string) {
  await api.deleteTrade(id);
  trades.value = trades.value.filter((t) => t.id !== id);
  showToast('已删除复盘记录');
}

// K-Line Modal + Prev/Next Navigation
const klineVisible = ref(false);
const klineStock = ref<any>(null);
const klineTrade = ref<TradeRecord | null>(null);
const klineNavList = ref<any[]>([]);
const klineNavIdx = ref(0);

function openStockKline(s: any, list?: any[]) {
  klineTrade.value = null;
  if (Array.isArray(list) && list.length > 1) {
    klineNavList.value = list;
    klineNavIdx.value = Math.max(0, list.findIndex((x) => x.code === s.code));
  } else {
    klineNavList.value = [];
    klineNavIdx.value = 0;
  }
  klineStock.value = { code: s.code, name: s.name, industry: s.ind || s.industry, market: s.market, cost_price: s.cost_price, isIndex: false };
  klineVisible.value = true;
}

function stepKlineNav(delta: number) {
  const list = klineNavList.value;
  if (!list.length) return;
  const next = (klineNavIdx.value + delta + list.length) % list.length;
  klineNavIdx.value = next;
  const s = list[next];
  klineTrade.value = null;
  klineStock.value = { code: s.code, name: s.name, industry: s.ind || s.industry, market: s.market, cost_price: s.cost_price, isIndex: false };
}

function openIndexKline(ix: any) {
  klineTrade.value = null;
  klineNavList.value = [];
  klineStock.value = { code: ix.symbol, name: ix.name, isIndex: true };
  klineVisible.value = true;
}

function openTradeKline(t: TradeRecord) {
  klineTrade.value = t;
  klineNavList.value = [];
  klineStock.value = { code: t.code, name: t.name, industry: t.industry, market: t.market, cost_price: t.buy_price, isIndex: false };
  klineVisible.value = true;
}

// PWA install prompt
const deferredPwaPrompt = ref<any>(null);
function onBeforeInstall(e: Event) {
  e.preventDefault();
  deferredPwaPrompt.value = e;
}
async function triggerPwaInstall() {
  if (!deferredPwaPrompt.value) return;
  deferredPwaPrompt.value.prompt();
  try { await deferredPwaPrompt.value.userChoice; } catch {}
  deferredPwaPrompt.value = null;
}

// 10-second live refresh timer
let timer: ReturnType<typeof setInterval> | null = null;
function toggleAutoRefresh() {
  autoRefresh.value = !autoRefresh.value;
}

onMounted(async () => {
  window.addEventListener('beforeinstallprompt', onBeforeInstall);
  document.addEventListener('click', () => {
    showSearchDrop.value = false;
    showWatchDrop.value = false;
    showHoldDrop.value = false;
    showHoldModalDrop.value = false;
  });
  await loadBootstrap();
  timer = setInterval(() => {
    if (autoRefresh.value && !document.hidden && activeTab.value !== 'alerts') {
      refreshAll(false);
    }
  }, 5000);
});

onBeforeUnmount(() => {
  window.removeEventListener('beforeinstallprompt', onBeforeInstall);
  if (timer) clearInterval(timer);
});
</script>
