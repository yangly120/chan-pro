<template>
  <div
    v-if="visible"
    class="fixed inset-0 z-50 h-[100dvh] bg-slate-900/45 backdrop-blur-[1px] flex items-start lg:items-center justify-center"
    :class="isFullscreen ? 'p-0' : 'lg:p-4'"
    @click.self="closeModal"
  >
    <div
      class="bg-white w-full flex flex-col overflow-hidden shadow-2xl border-0 lg:border border-[#e2e8f0]"
      :class="isFullscreen ? 'h-[100dvh] max-w-full rounded-none px-2 lg:px-5 py-2 lg:py-3' : 'h-[100dvh] lg:h-[94vh] lg:w-[94vw] lg:max-w-[1480px] lg:rounded-xl px-1.5 lg:px-5 py-2 lg:py-4'"
      style="padding-top: calc(8px + var(--safe-top)); padding-bottom: calc(6px + var(--safe-bottom));"
    >
      <!-- Top Header (1:1 identical to chan-chrome-ext .modal-head on desktop; ultra-compact on mobile) -->
      <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-2 lg:gap-3 mb-2 shrink-0">
        <div class="flex items-start lg:items-center justify-between gap-2 min-w-0 flex-1">
          <div class="flex items-center gap-1.5 sm:gap-2 flex-wrap min-w-0 flex-1">
            <span class="inline-flex items-center gap-1.5 whitespace-nowrap">
              <strong class="text-[15px] sm:text-[17px] text-slate-900 whitespace-nowrap">{{ stock?.name || stock?.code }} ({{ stock?.code }})</strong>
              <span v-if="!isIndex && stock?.code" :class="['text-[10px] px-1 rounded font-bold', getBoardTag(stock.code).cls]">{{ getBoardTag(stock.code).label }}</span>
              <span v-if="stock?.industry" class="text-[10px] sm:text-[11px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ stock.industry }}</span>
            </span>
            <span class="inline-flex items-center gap-1 sm:gap-1.5 flex-wrap">
              <span v-if="analysis?.sell_badge" :class="['text-[10px] sm:text-[11px] px-1.5 sm:px-2 py-0.5 rounded', sellBadgeClass(analysis.sell_level)]">{{ analysis.sell_badge }}</span>
              <span v-if="analysis?.buy_type" :class="['text-[10px] sm:text-[11px] px-1.5 sm:px-2 py-0.5 rounded', buyTagClass(analysis.buy_type)]">{{ analysis.buy_type }}·{{ analysis.buy_strength || '' }}</span>
              <span v-if="dailyTag" :class="['text-[10px] sm:text-[11px] px-1.5 sm:px-2 py-0.5 rounded border font-semibold', (dailyTag.includes('顶背驰') || dailyTag.includes('破位')) ? 'bg-[#fef2f2] text-[#dc2626] border-[#fecaca] font-bold' : 'bg-[#f0fdf4] text-[#15803d] border-[#bbf7d0]']">{{ dailyTag }}</span>
              <span v-if="sectorTag" :class="['text-[10px] sm:text-[11px] px-1.5 sm:px-2 py-0.5 rounded', sectorTagClass(sectorTag)]">{{ sectorTag }}</span>
              <span v-for="wt in (analysis?.warn_tags || [])" :key="wt" class="text-[10px] sm:text-[11px] px-1.5 py-0.5 rounded bg-[#fff7ed] text-[#c2410c] border border-[#fed7aa] font-semibold">{{ String(wt).startsWith('⚠') ? wt : `⚠️${wt}` }}</span>
              <span v-if="analysis?.div_info" :title="`MACD力度面积对比：前段 ${analysis.div_info.prev_area} → 当前 ${analysis.div_info.cur_area}`" class="text-[10px] sm:text-[11px] px-1.5 sm:px-2 py-0.5 rounded border font-semibold cursor-help" :class="analysis.div_info.type === '顶背驰' ? 'bg-rose-50 text-rose-700 border-rose-200' : 'bg-emerald-50 text-emerald-700 border-emerald-200'">
                {{ analysis.div_info.type === '顶背驰' ? '📉' : '📈' }} {{ analysis.div_info.type }}力度-{{ analysis.div_info.shrink_pct }}%
              </span>
              <span v-if="techScore" :title="scoreDetail || ''" :class="['inline-flex items-center justify-center min-w-[30px] sm:min-w-[34px] h-[20px] sm:h-[22px] px-1.5 sm:px-2 rounded-full text-[11px] sm:text-xs whitespace-nowrap cursor-help', scoreBadgeClass(techScore)]">{{ techScore }}</span>
            </span>
          </div>
          <button @click="closeModal" class="lg:hidden px-2.5 py-1 text-xs font-bold rounded-lg bg-slate-900 text-white shrink-0 whitespace-nowrap">← 返回</button>
        </div>

        <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar lg:overflow-visible shrink-0 whitespace-nowrap">
          <div v-if="navTotal && navTotal > 1" class="inline-flex border border-[#e2e8f0] rounded-lg overflow-hidden shrink-0">
            <button @click="$emit('nav-step', -1)" class="px-2 py-1 text-xs font-semibold bg-white text-[#475569] hover:bg-slate-50 border-r border-[#e2e8f0]" title="上一只 (←)">◀<span class="hidden sm:inline ml-0.5">上一只</span></button>
            <span class="px-1.5 sm:px-2 py-1 text-[11px] font-mono text-slate-500 bg-[#f8fafc] border-r border-[#e2e8f0]">{{ (navIndex ?? 0) + 1 }}/{{ navTotal }}</span>
            <button @click="$emit('nav-step', 1)" class="px-2 py-1 text-xs font-semibold bg-white text-[#475569] hover:bg-slate-50" title="下一只 (→)"><span class="hidden sm:inline mr-0.5">下一只</span>▶</button>
          </div>
          <div class="inline-flex border border-[#e2e8f0] rounded-lg overflow-hidden shrink-0">
            <button
              v-for="p in periods"
              :key="p.val"
              @click="switchPeriod(p.val)"
              :class="[
                'px-2 sm:px-2.5 py-1 text-xs font-semibold border-r border-[#e2e8f0] last:border-r-0 transition',
                curPeriod === p.val ? 'bg-[#eff6ff] text-[#1d4ed8]' : 'bg-white text-[#64748b] hover:bg-slate-50',
              ]"
            >
              <span class="sm:hidden">{{ p.val === 'day' ? '日线' : p.val === 'm30' ? '30分' : '15分' }}</span>
              <span class="hidden sm:inline">{{ p.label }}</span>
            </button>
          </div>

          <button
            v-if="!isIndex && stock"
            @click="$emit('add-watch', { code: stock.code, name: stock.name, industry: stock.industry || '', market: stock.market || '' })"
            :class="[
              'px-2 sm:px-2.5 py-1 text-xs font-semibold rounded-md border transition shrink-0',
              inWatch ? 'bg-[#fefce8] border-[#fde047] text-[#a16207]' : 'bg-white border-[#e2e8f0] text-slate-700 hover:bg-slate-50',
            ]"
          >
            {{ inWatch ? '✓ 已观察' : '⭐ 观察' }}
          </button>
          <button
            v-if="!isIndex && stock"
            @click="$emit('add-holding', { code: stock.code, name: stock.name, industry: stock.industry || '', market: stock.market || '', price: livePrice })"
            :class="[
              'px-2 sm:px-2.5 py-1 text-xs font-semibold rounded-md border transition shrink-0',
              inHold ? 'bg-[#eff6ff] border-[#93c5fd] text-[#1d4ed8]' : 'bg-[#2563eb] border-[#2563eb] text-white hover:bg-[#1d4ed8]',
            ]"
          >
            {{ inHold ? '✓ 已持仓' : '+ 持仓' }}
          </button>
          <button
            v-if="stock"
            @click="toggleDualMode"
            :class="[
              'hidden lg:inline-flex px-2.5 py-1 text-xs font-bold rounded-md border transition shrink-0',
              dualMode ? 'bg-indigo-600 border-indigo-600 text-white shadow-sm' : 'bg-white border-[#e2e8f0] text-slate-700 hover:bg-slate-50',
            ]"
            title="区间套双周期同屏：左侧日线大级别 + 右侧30分/15分精细结构"
          >
            {{ dualMode ? '🪟 退出双屏' : '🪟 双周期同屏' }}
          </button>
          <button
            v-if="stock"
            @click="toggleBacktest"
            :disabled="btLoading"
            :class="[
              'px-2 sm:px-2.5 py-1 text-xs font-bold rounded-md border transition shrink-0',
              btActive
                ? 'bg-amber-500 border-amber-500 text-white shadow-sm'
                : 'bg-white dark:bg-slate-800 border-[#e2e8f0] dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-50',
            ]"
          >
            {{ btLoading ? '回测中…' : btActive ? '📊 退出回测' : '📊 历史回测' }}
          </button>
          <button
            v-if="!isIndex && stock"
            @click="$emit('ai-diagnose', { code: stock.code, name: stock.name, industry: stock.industry || '', cost_price: stock.cost_price || 0, livePrice, livePct, dailyTag, sectorTag, techScore })"
            class="px-2 sm:px-2.5 py-1 text-xs font-bold rounded-md bg-gradient-to-r from-[#7c3aed] to-[#2563eb] text-white hover:opacity-90 transition shrink-0"
          >
            🤖 AI 诊股
          </button>
          <button @click="toggleModalFullscreen" class="hidden lg:inline-flex px-2.5 py-1 text-xs font-semibold rounded-md bg-white border border-[#e2e8f0] text-slate-700 hover:bg-slate-50">
            {{ isFullscreen ? '退出全屏' : '⛶ 全屏' }}
          </button>
          <button @click="closeModal" class="hidden lg:inline-flex px-2.5 py-1 text-xs font-semibold rounded-md bg-white border border-[#e2e8f0] text-slate-700 hover:bg-slate-50">✕ 关闭</button>
        </div>
      </div>

      <!-- Clean Single-Line Metric Strip (scrollable 1 line on mobile, wrapped on desktop) -->
      <div v-if="analysis" class="px-2.5 sm:px-3 py-1.5 sm:py-2 mb-2 bg-[#f8fafc] border border-[#e2e8f0] rounded-[7px] text-[11px] sm:text-xs text-[#334155] shrink-0 flex items-center overflow-x-auto no-scrollbar whitespace-nowrap sm:flex-wrap gap-x-2 gap-y-1 font-mono">
        <span>现价: <strong :class="livePct >= 0 ? 'text-up' : 'text-down'">{{ livePrice ? livePrice.toFixed(2) : analysis.price }} ({{ fmtPct(livePct) }})</strong></span>
        <template v-if="stock?.cost_price && stock.cost_price > 0">
          <span class="text-slate-300">|</span>
          <span>成本: <strong>{{ stock.cost_price }}</strong> (<strong :class="(analysis.pnl_pct ?? 0) >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(analysis.pnl_pct) }}</strong>)</span>
        </template>
        <template v-if="analysis.zhongshu?.zg">
          <span class="text-slate-300">|</span>
          <span>中枢: <strong>[{{ Number(analysis.zhongshu.zd).toFixed(2) }} ~ {{ Number(analysis.zhongshu.zg).toFixed(2) }}]</strong></span>
        </template>
        <template v-if="analysis.stop_loss_px && !isIndex">
          <span class="text-slate-300">|</span>
          <span>防守位: <strong>{{ analysis.stop_loss_px }}</strong></span>
        </template>
        <template v-if="analysis.zhongshu?.zd && !isIndex">
          <span class="text-slate-300">|</span>
          <span>清仓底线: <strong class="text-up">{{ Number(analysis.zhongshu.zd).toFixed(2) }}</strong></span>
        </template>
        <template v-if="analysis.vol_ratio !== undefined && analysis.vol_ratio !== null">
          <span class="text-slate-300">|</span>
          <span>量比: <strong>{{ Number(analysis.vol_ratio).toFixed(2) }}</strong></span>
        </template>
        <template v-if="analysis.boll_pos !== undefined && analysis.boll_pos !== null">
          <span class="text-slate-300">|</span>
          <span>BOLL位置: <strong>{{ Math.round(Number(analysis.boll_pos) * 100) }}%</strong></span>
        </template>
        <template v-if="analysis.kdj_j !== undefined && analysis.kdj_j !== null">
          <span class="text-slate-300">|</span>
          <span>KDJ-J: <strong class="text-[#7c3aed]">{{ Number(analysis.kdj_j).toFixed(1) }}</strong></span>
        </template>
      </div>

      <!-- Historical Backtest Summary Strip (Shown when btActive) -->
      <div
        v-if="btActive"
        class="mb-2 px-2.5 sm:px-3 py-2 rounded-lg border text-[11px] sm:text-xs shrink-0 space-y-1.5"
        :class="dark ? 'bg-slate-900/90 border-amber-800/60 text-slate-200' : 'bg-amber-50/70 border-amber-200 text-slate-700'"
      >
        <div class="flex items-center justify-between gap-2 flex-wrap">
          <div class="flex items-center gap-1.5 flex-wrap">
            <span class="font-bold text-amber-700 dark:text-amber-400">📊 V3.3 历史回测</span>
            <div class="inline-flex rounded-md border border-amber-300/80 dark:border-slate-700 overflow-hidden bg-white dark:bg-slate-800">
              <button
                v-for="m in btModes"
                :key="m.id"
                @click="switchBtMode(m.id)"
                :class="['px-2 py-0.5 text-[11px] font-semibold transition', btMode === m.id ? 'bg-amber-500 text-white' : 'text-slate-600 dark:text-slate-300 hover:bg-amber-50 dark:hover:bg-slate-700']"
              >{{ m.label }}</button>
            </div>
            <span v-if="btResult?.range" class="text-[10px] text-slate-500 dark:text-slate-400 num-tabular">{{ btResult.range }} ({{ btResult.bars_tested }}根K线)</span>
          </div>
          <div class="flex items-center gap-2">
            <button
              v-if="btResult?.trades?.length"
              @click="btShowList = !btShowList"
              class="px-2 py-0.5 rounded bg-white dark:bg-slate-800 border border-amber-300 dark:border-slate-600 text-[11px] font-semibold text-amber-800 dark:text-amber-300 hover:bg-amber-100/50"
            >
              {{ btShowList ? '收起明细 ▲' : `查看 ${btResult.trades.length} 笔明细 ▼` }}
            </button>
          </div>
        </div>

        <div v-if="btLoading" class="text-slate-500 dark:text-slate-400">正在逐根 K 线回放缠论中枢与 V3.3 买卖点（严格无未来函数）...</div>
        <div v-else-if="btError" class="text-rose-600 dark:text-rose-400">{{ btError }}</div>
        <div v-else-if="btResult?.summary" class="flex items-center gap-x-3 gap-y-1 flex-wrap num-tabular">
          <span>信号数: <strong>{{ btResult.summary.total }} 笔</strong> (盈{{ btResult.summary.wins }}/亏{{ btResult.summary.losses }})</span>
          <span>胜率: <strong :class="btResult.summary.win_rate >= 50 ? 'text-up' : 'text-down'">{{ btResult.summary.win_rate }}%</strong></span>
          <span>策略收益: <strong :class="btResult.summary.strategy_return_pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(btResult.summary.strategy_return_pct) }}</strong></span>
          <span>同期持股: <strong :class="btResult.summary.buy_hold_pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(btResult.summary.buy_hold_pct) }}</strong></span>
          <span>盈亏比: <strong>{{ btResult.summary.profit_loss_ratio >= 99 ? '∞' : btResult.summary.profit_loss_ratio }}</strong></span>
          <span>最大回撤: <strong class="text-down">-{{ btResult.summary.max_drawdown_pct }}%</strong></span>
          <span>均持: <strong>{{ btResult.summary.avg_hold_days }}天</strong></span>
        </div>

        <!-- Expandable Backtest Trade List -->
        <div v-if="btShowList && btResult?.trades?.length" class="max-h-36 overflow-y-auto rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900">
          <table class="w-full text-left border-collapse text-[11px] num-tabular">
            <thead>
              <tr class="bg-slate-50 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-700">
                <th class="py-1 px-2">#</th>
                <th class="py-1 px-2">买入 → 卖出</th>
                <th class="py-1 px-2">买价 → 卖价</th>
                <th class="py-1 px-2">买点信号</th>
                <th class="py-1 px-2">卖出触发</th>
                <th class="py-1 px-2 text-right">盈亏%</th>
                <th class="py-1 px-2 text-right">持有</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
              <tr v-for="(tr, i) in btResult.trades" :key="i">
                <td class="py-1 px-2 text-slate-400">{{ Number(i) + 1 }}</td>
                <td class="py-1 px-2 whitespace-nowrap">{{ tr.buy_date }} → {{ tr.sell_date }}</td>
                <td class="py-1 px-2 whitespace-nowrap">{{ tr.buy_price.toFixed(2) }} → {{ tr.sell_price.toFixed(2) }}</td>
                <td class="py-1 px-2 whitespace-nowrap text-blue-600 dark:text-blue-400">{{ tr.buy_signal }}</td>
                <td class="py-1 px-2 whitespace-nowrap">{{ tr.sell_signal }}</td>
                <td class="py-1 px-2 text-right font-bold" :class="tr.pnl_pct >= 0 ? 'text-up' : 'text-down'">{{ fmtPct(tr.pnl_pct) }}</td>
                <td class="py-1 px-2 text-right text-slate-500">{{ tr.hold_days }}天</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- KLineChart 3-Panel Canvas (K-Line + BOLL + Orange Bi + Zhongshu | MACD | KDJ) -->
      <div class="flex-1 relative min-h-0 p-1.5 sm:p-2" :class="dark ? 'bg-[#0b1120]' : 'bg-white'">
        <div v-if="loading" class="absolute inset-0 z-10 flex items-center justify-center text-sm" :class="dark ? 'bg-[#0b1120]/85 text-slate-300' : 'bg-white/80 text-slate-500'">
          正在拉取实时 K 线并计算缠论中枢...
        </div>
        <div
          v-if="loadingMore && !loading"
          class="absolute top-3 left-14 z-20 px-2.5 py-1 rounded-full text-[11px] font-semibold shadow-md border flex items-center gap-1.5"
          :class="dark ? 'bg-slate-800/95 border-blue-700 text-blue-300' : 'bg-white/95 border-blue-200 text-blue-700'"
        >
          <span class="inline-block w-2.5 h-2.5 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></span>
          正在动态加载更多历史 K 线与中枢...
        </div>
        <div
          v-else-if="loadedBars > 0 && !loading && !errMsg"
          class="absolute top-2.5 right-4 z-20 text-[10px] px-2 py-0.5 rounded-full pointer-events-none select-none num-tabular"
          :class="dark ? 'bg-slate-800/80 text-slate-400' : 'bg-slate-100/85 text-slate-500'"
        >
          {{ loadedBars }}根K线{{ hasMoreHistory ? ' · 左拖/缩小加载更多' : ' · 已全量加载' }}
        </div>
        <div v-if="errMsg" class="absolute inset-0 z-10 flex items-center justify-center text-red-500 text-sm px-4 text-center" :class="dark ? 'bg-[#0b1120]/90' : 'bg-white/90'">
          {{ errMsg }}
        </div>
        <div :class="dualMode ? 'w-full h-full grid grid-cols-2 gap-2' : 'w-full h-full'">
          <div v-if="dualMode" class="relative h-full flex flex-col rounded-lg border overflow-hidden" :class="dark ? 'border-slate-800 bg-[#0b1120]' : 'border-slate-200 bg-white'">
            <div class="px-2.5 py-1 text-[11px] font-bold border-b flex items-center justify-between shrink-0" :class="dark ? 'border-slate-800 bg-slate-900/70 text-slate-200' : 'border-slate-100 bg-slate-50 text-slate-700'">
              <span>📅 日线（大级别趋势）</span>
              <span v-if="dualDayBadge" class="text-[10px] font-semibold text-blue-600 dark:text-blue-400">{{ dualDayBadge }}</span>
            </div>
            <div ref="dayChartEl" class="flex-1 w-full min-h-0"></div>
          </div>
          <div class="relative h-full flex flex-col rounded-lg border overflow-hidden" :class="dark ? 'border-slate-800 bg-[#0b1120]' : 'border-slate-200 bg-white'">
            <div v-if="dualMode" class="px-2.5 py-1 text-[11px] font-bold border-b flex items-center justify-between shrink-0" :class="dark ? 'border-slate-800 bg-slate-900/70 text-slate-200' : 'border-slate-100 bg-slate-50 text-slate-700'">
              <span>⏱️ {{ curPeriod === 'm15' ? '15分钟' : '30分钟' }}（操作级别）</span>
              <span class="text-[10px] font-normal text-slate-400">滚轮缩放 · 拖拽平移</span>
            </div>
            <div ref="chartEl" class="flex-1 w-full min-h-0"></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue';
import { ActionType } from 'klinecharts';
import { api, type TradeRecord } from '../services/api';
import { buyTagClass, fmtPct, getBoardTag, matchTradeBarIndex, scoreBadgeClass, sectorTagClass, sellBadgeClass } from '../utils/chan';
import {
  applyChanDataAndOverlays,
  createChanKLineInstance,
  disposeKLineChart,
  type KLineChartInstance,
  type TradeMarkerInput,
} from '../utils/chanKline';

const props = defineProps<{
  visible: boolean;
  stock: { code: string; name: string; industry?: string; market?: string; cost_price?: number; isIndex?: boolean } | null;
  defaultPeriod: 'm30' | 'm15' | 'day';
  tradeOverlay?: TradeRecord | null;
  allTrades?: TradeRecord[];
  inHold?: boolean;
  inWatch?: boolean;
  navIndex?: number;
  navTotal?: number;
  dark?: boolean;
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'nav-step', delta: number): void;
  (e: 'add-holding', s: { code: string; name: string; industry: string; market: string; price?: number }): void;
  (e: 'add-watch', s: { code: string; name: string; industry: string; market: string }): void;
  (e: 'ai-diagnose', ctx: { code: string; name: string; industry: string; cost_price: number; livePrice: number; livePct: number; dailyTag: string; sectorTag: string; techScore: number | null }): void;
}>();

const periods = [
  { val: 'day' as const, label: '日线(前复权)' },
  { val: 'm30' as const, label: '30分钟' },
  { val: 'm15' as const, label: '15分钟' },
];

const chartEl = ref<HTMLElement | null>(null);
const curPeriod = ref<'m30' | 'm15' | 'day'>('m30');
const isFullscreen = ref(false);
const loading = ref(false);
const errMsg = ref('');
const analysis = ref<Record<string, any> | null>(null);
const techScore = ref<number | null>(null);
const scoreDetail = ref('');
const dailyTag = ref('');
const sectorTag = ref('');
const livePrice = ref<number>(0);
const livePct = ref<number>(0);
const isIndex = ref(false);
let chartInst: KLineChartInstance | null = null;
const MAX_HISTORY_BARS = 640;
const curBarCount = ref(240);
const loadedBars = ref(0);
const loadingMore = ref(false);
const hasMoreHistory = ref(true);
let zoomDebounce: ReturnType<typeof setTimeout> | null = null;

// Historical Backtest State
const btModes = [
  { id: 'buy23' as const, label: '三买/二买' },
  { id: 'high_win' as const, label: '🏆高胜率' },
  { id: 'all' as const, label: '全部买点' },
];
const btActive = ref(false);
const btLoading = ref(false);
const btError = ref('');
const btMode = ref<'buy23' | 'high_win' | 'all'>('buy23');
const btResult = ref<any>(null);
const btShowList = ref(false);

async function runBacktest() {
  if (!props.stock) return;
  btLoading.value = true;
  btError.value = '';
  try {
    const res = await api.runStockBacktest(props.stock.code, curPeriod.value, btMode.value, isIndex.value);
    if (!res.ok) {
      btError.value = res.error || '回测失败';
      btResult.value = null;
    } else {
      btResult.value = res;
    }
  } catch (e) {
    btError.value = e instanceof Error ? e.message : String(e);
    btResult.value = null;
  } finally {
    btLoading.value = false;
  }
  await loadAndRender(true);
}

async function toggleBacktest() {
  if (btActive.value) {
    btActive.value = false;
    btResult.value = null;
    btShowList.value = false;
    await loadAndRender(true);
  } else {
    btActive.value = true;
    await runBacktest();
  }
}

async function switchBtMode(m: 'buy23' | 'high_win' | 'all') {
  if (btMode.value === m) return;
  btMode.value = m;
  await runBacktest();
}

function disposeChart() {
  if (chartInst && chartEl.value) {
    disposeKLineChart(chartEl.value);
  }
  chartInst = null;
}

function handleResize() {
  if (chartInst) chartInst.resize();
  if (dayChart) dayChart.resize();
}

function toggleModalFullscreen() {
  isFullscreen.value = !isFullscreen.value;
  nextTick(() => setTimeout(handleResize, 60));
}

async function loadAndRender(_skipBtReset = false, silentExpand = false) {
  if (!props.visible || !props.stock) return;
  if (silentExpand) {
    loadingMore.value = true;
  } else {
    loading.value = true;
    errMsg.value = '';
    dailyTag.value = '';
    sectorTag.value = '';
    techScore.value = null;
  }
  isIndex.value = Boolean(props.stock.isIndex);

  try {
    const code = props.stock.code;
    const prevBarSpace = chartInst ? chartInst.getBarSpace() : undefined;
    const prevRange = chartInst ? chartInst.getVisibleRange() : null;
    const prevBars = loadedBars.value;

    const data = await api.fetchKlineDetail(code, curPeriod.value, props.stock.cost_price || 0, isIndex.value, curBarCount.value);
    const res = data?.analysis;
    if (!data?.ok || !res || !res.chart) {
      if (!silentExpand) errMsg.value = data?.error || 'K 线结构不足，无法绘制缠论中枢';
      loading.value = false;
      loadingMore.value = false;
      return;
    }

    dailyTag.value = data.daily_tag || '';
    sectorTag.value = data.sector_tag || '';
    techScore.value = data.tech_score ?? null;
    scoreDetail.value = data.score_detail || '';
    analysis.value = res;
    livePrice.value = Number(data.price || res.price || 0);
    livePct.value = Number(data.pct_chg ?? 0);

    await nextTick();
    if (!chartEl.value) return;
    const c = res.chart;
    const dates: string[] = c.dates || [];
    const fullDates: string[] = c.full_dates || dates;
    loadedBars.value = dates.length;
    hasMoreHistory.value = curBarCount.value < MAX_HISTORY_BARS && dates.length >= curBarCount.value - 5;

    const isMob = window.innerWidth <= 768;
    const isDarkMode = Boolean(props.dark);

    if (!chartInst || !silentExpand) {
      disposeChart();
      chartInst = createChanKLineInstance(chartEl.value, isDarkMode, isMob, curPeriod.value);
      if (!chartInst) return;
      chartInst.subscribeAction(ActionType.OnVisibleRangeChange, (range: any) => {
        if (!props.visible || loadingMore.value || !hasMoreHistory.value) return;
        const fromIdx = typeof range?.from === 'number' ? range.from : 999;
        if (fromIdx <= 15 && curBarCount.value < MAX_HISTORY_BARS) {
          if (zoomDebounce) clearTimeout(zoomDebounce);
          zoomDebounce = setTimeout(() => {
            if (!props.visible || loadingMore.value || curBarCount.value >= MAX_HISTORY_BARS) return;
            curBarCount.value = MAX_HISTORY_BARS;
            loadAndRender(true, true);
          }, 220);
        }
      });
    }

    const tradeMarkers: TradeMarkerInput[] = [];
    if (btActive.value && Array.isArray(btResult.value?.trades)) {
      for (const tr of btResult.value.trades) {
        tradeMarkers.push({
          buyIdx: dates.indexOf(tr.buy_date),
          sellIdx: dates.indexOf(tr.sell_date),
          buyPrice: Number(tr.buy_price) || 0,
          sellPrice: Number(tr.sell_price) || 0,
          pnlPct: Number(tr.pnl_pct) || 0,
          isOpen: Boolean(tr.is_open),
        });
      }
    } else {
      const tradesForStock = props.tradeOverlay
        ? [props.tradeOverlay]
        : (props.allTrades || []).filter((t) => t.code === code);
      for (const tr of tradesForStock) {
        tradeMarkers.push({
          buyIdx: matchTradeBarIndex(fullDates, tr.buy_date),
          sellIdx: matchTradeBarIndex(fullDates, tr.sell_date),
          buyPrice: Number(tr.buy_price) || 0,
          sellPrice: Number(tr.sell_price) || 0,
          pnlPct: Number(tr.pnl_pct) || 0,
        });
      }
    }

    const defaultBarSpace = btActive.value ? (isMob ? 5 : 7) : (isMob ? 7 : 10);
    applyChanDataAndOverlays(chartInst, c, {
      isDark: isDarkMode,
      stopLossPx: res.stop_loss_px,
      costPrice: props.stock.cost_price,
      isIndex: isIndex.value,
      trades: tradeMarkers,
      barSpace: silentExpand && prevBarSpace ? prevBarSpace : defaultBarSpace,
    });

    if (silentExpand && prevRange && prevBars > 0 && dates.length > prevBars) {
      const added = dates.length - prevBars;
      chartInst.scrollToDataIndex(Math.min(dates.length - 1, (prevRange.to || prevBars) + added));
    }
  } catch (e) {
    if (!silentExpand) errMsg.value = '加载 K 线失败：' + (e instanceof Error ? e.message : String(e));
  } finally {
    loading.value = false;
    loadingMore.value = false;
  }
}

function switchPeriod(p: 'm30' | 'm15' | 'day') {
  curPeriod.value = p;
  curBarCount.value = p === 'day' ? 200 : 240;
  hasMoreHistory.value = true;
  if (btActive.value) {
    runBacktest();
  } else {
    loadAndRender();
  }
}

let pushedHistory = false;
function closeModal() {
  if (pushedHistory) {
    pushedHistory = false;
    try { history.back(); } catch {}
  }
  emit('close');
}
function handlePopstate() {
  if (props.visible) {
    pushedHistory = false;
    emit('close');
  }
}

function handleKeydown(e: KeyboardEvent) {
  if (!props.visible) return;
  if (e.key === 'Escape') {
    closeModal();
  } else if (e.key === 'ArrowLeft' && props.navTotal && props.navTotal > 1) {
    emit('nav-step', -1);
  } else if (e.key === 'ArrowRight' && props.navTotal && props.navTotal > 1) {
    emit('nav-step', 1);
  }
}

// Dual-Timeframe (区间套: Left Daily + Right m30/m15)
const dualMode = ref(false);
const dayChartEl = ref<HTMLDivElement | null>(null);
const dualDayBadge = ref('');
let dayChart: KLineChartInstance | null = null;

function disposeDayChart() {
  if (dayChart && dayChartEl.value) {
    disposeKLineChart(dayChartEl.value);
  }
  dayChart = null;
}

async function renderDualDayChart() {
  if (!dualMode.value || !props.stock) return;
  try {
    const res = await api.fetchKlineDetail(props.stock.code, 'day', props.stock.cost_price || 0, !!props.stock.isIndex, 160);
    if (!res?.ok || !res.analysis?.chart) return;
    const ch = res.analysis.chart;
    dualDayBadge.value = res.analysis.sell_badge || '';
    await nextTick();
    if (!dayChartEl.value) return;
    disposeDayChart();
    const isDk = Boolean(props.dark);
    const isMob = window.innerWidth <= 768;
    dayChart = createChanKLineInstance(dayChartEl.value, isDk, isMob, 'day');
    if (!dayChart) return;
    applyChanDataAndOverlays(dayChart, ch, {
      isDark: isDk,
      isIndex: Boolean(props.stock.isIndex),
      barSpace: isMob ? 6 : 8,
    });
  } catch {}
}

async function toggleDualMode() {
  dualMode.value = !dualMode.value;
  await nextTick();
  if (dualMode.value) {
    if (curPeriod.value === 'day') {
      curPeriod.value = 'm30';
      await loadAndRender();
    }
    await renderDualDayChart();
    setTimeout(() => { handleResize(); dayChart?.resize(); }, 60);
  } else {
    disposeDayChart();
    setTimeout(() => handleResize(), 60);
  }
}

watch(
  () => props.dark,
  () => {
    if (props.visible && props.stock) {
      loadAndRender();
      if (dualMode.value) renderDualDayChart();
    }
  }
);

watch(
  () => [props.visible, props.stock?.code, props.tradeOverlay?.id],
  ([vis], prev) => {
    const wasVis = Boolean(prev?.[0]);
    if (vis) {
      document.documentElement.style.overflow = 'hidden';
      curPeriod.value = props.tradeOverlay ? 'day' : props.defaultPeriod || 'm30';
      curBarCount.value = curPeriod.value === 'day' ? 200 : 240;
      loadedBars.value = 0;
      hasMoreHistory.value = true;
      btActive.value = false;
      btResult.value = null;
      btShowList.value = false;
      btError.value = '';
      loadAndRender();
      if (dualMode.value) renderDualDayChart();
      if (!wasVis) {
        if (!pushedHistory) {
          try { history.pushState({ klineModal: true }, ''); pushedHistory = true; } catch {}
        }
        window.addEventListener('resize', handleResize);
        window.addEventListener('keydown', handleKeydown);
        window.addEventListener('popstate', handlePopstate);
      }
    } else {
      document.documentElement.style.overflow = '';
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('keydown', handleKeydown);
      window.removeEventListener('popstate', handlePopstate);
      disposeDayChart();
      disposeChart();
    }
  }
);

onBeforeUnmount(() => {
  document.documentElement.style.overflow = '';
  window.removeEventListener('resize', handleResize);
  window.removeEventListener('keydown', handleKeydown);
  window.removeEventListener('popstate', handlePopstate);
  disposeDayChart();
  disposeChart();
});
</script>
