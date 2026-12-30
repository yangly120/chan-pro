<template>
  <div class="space-y-3 pb-6">
    <!-- 5 KPI Summary Cards (1:1 identical to chan-chrome-ext .j-stats) -->
    <div class="grid grid-cols-2 lg:grid-cols-5 gap-2.5">
      <div class="bg-white rounded-[10px] px-3.5 py-3 border border-[#e2e8f0] min-w-0">
        <div class="text-[11px] font-semibold text-[#64748b]">累计已平仓</div>
        <div class="text-[18px] font-bold text-slate-900 mt-1">{{ stats.total }} 笔</div>
        <div class="text-[11px] text-[#64748b] mt-0.5">盈 {{ stats.wins }} 笔 · 亏 {{ stats.losses }} 笔</div>
      </div>
      <div class="bg-white rounded-[10px] px-3.5 py-3 border border-[#e2e8f0] min-w-0">
        <div class="text-[11px] font-semibold text-[#64748b]">实盘胜率</div>
        <div class="text-[18px] font-bold mt-1" :class="stats.winRate >= 50 ? 'text-up' : 'text-down'">
          {{ stats.total ? `${Number(stats.winRate.toFixed(1))}%` : '--' }}
        </div>
        <div class="text-[11px] text-[#64748b] mt-0.5">全部已平仓实盘胜率</div>
      </div>
      <div class="bg-white rounded-[10px] px-3.5 py-3 border border-[#e2e8f0] min-w-0">
        <div class="text-[11px] font-semibold text-[#64748b]">累计净盈亏</div>
        <div class="text-[18px] font-bold mt-1" :class="stats.totalAmt >= 0 ? 'text-up' : 'text-down'">
          {{ stats.total ? `${fmtAmt(stats.totalAmt)} 元` : '--' }}
        </div>
        <div class="text-[11px] text-[#64748b] mt-0.5">累计本金 {{ stats.totalCapWan }} 万</div>
      </div>
      <div class="bg-white rounded-[10px] px-3.5 py-3 border border-[#e2e8f0] min-w-0">
        <div class="text-[11px] font-semibold text-[#64748b]">笔均盈亏 / 盈亏比</div>
        <div class="text-[18px] font-bold mt-1" :class="stats.avgPct >= 0 ? 'text-up' : 'text-down'">
          {{ stats.total ? fmtPct(stats.avgPct) : '--' }}
        </div>
        <div class="text-[11px] text-[#64748b] mt-0.5 truncate">
          均盈 {{ stats.wins ? fmtPct(stats.avgWin) : '--' }} · 均亏 {{ stats.losses ? fmtPct(-stats.avgLoss) : '--' }} · 盈亏比 {{ stats.rr }}
        </div>
      </div>
      <div class="bg-white rounded-[10px] px-3.5 py-3 border border-[#e2e8f0] col-span-2 lg:col-span-1 min-w-0">
        <div class="text-[11px] font-semibold text-[#64748b]">最佳 / 最差单笔</div>
        <div class="text-[13px] font-bold mt-1 truncate">
          <template v-if="stats.best">
            🏆 <span class="text-up">{{ stats.best.name }} {{ fmtPct(stats.best.pnl_pct) }}</span>
            <span class="text-[11px] font-normal text-slate-600"> ({{ fmtAmt(stats.best.pnl_amount) }}元)</span>
          </template>
          <template v-else>--</template>
        </div>
        <div class="text-[11px] text-[#64748b] mt-1 truncate">
          <template v-if="stats.worst">
            最差: <span class="font-semibold" :class="stats.worst.pnl_pct >= 0 ? 'text-up' : 'text-down'">{{ stats.worst.name }} {{ fmtPct(stats.worst.pnl_pct) }}</span>
            <span> ({{ fmtAmt(stats.worst.pnl_amount) }}元)</span>
          </template>
          <template v-else>--</template>
        </div>
      </div>
    </div>

    <!-- Inline Quick Trade Backfill Bar (Clean 2-col grid on mobile, inline flex on desktop) -->
    <div class="bg-white rounded-xl p-3 border border-[#e2e8f0] space-y-2">
      <div class="grid grid-cols-2 sm:flex sm:items-center gap-1.5 sm:flex-wrap text-xs">
        <div class="relative col-span-2 sm:col-span-1">
          <input
            v-model="quick.code"
            @input="onQuickCodeInput"
            @focus="showQuickDrop = true"
            class="w-full sm:w-40 h-8 px-2.5 border border-[#e2e8f0] rounded-lg outline-none focus:border-[#2563eb]"
            placeholder="代码/名称/拼音(shzk)"
          />
          <div v-if="showQuickDrop && quickHits.length" class="absolute left-0 top-9 w-full sm:w-60 bg-white border border-slate-200 rounded-xl shadow-xl z-50 max-h-52 overflow-y-auto divide-y divide-slate-100">
            <button v-for="s in quickHits" :key="s.code" @mousedown.prevent="pickQuickCode(s)" class="w-full px-3 py-2 text-left hover:bg-blue-50 flex justify-between text-xs">
              <span class="font-bold">{{ s.name }} <span class="font-mono font-normal text-slate-400">{{ s.code }}</span></span>
              <span class="text-[11px] text-slate-400">{{ s.ind }}</span>
            </button>
          </div>
        </div>
        <input v-model.number="quick.buy_price" type="number" step="0.001" class="w-full sm:w-20 h-8 px-2 border border-[#e2e8f0] rounded-lg" placeholder="买入价" />
        <input v-model.number="quick.sell_price" type="number" step="0.001" class="w-full sm:w-20 h-8 px-2 border border-[#e2e8f0] rounded-lg" placeholder="卖出价" />
        <input v-model.number="quick.shares" type="number" step="100" class="w-full sm:w-24 h-8 px-2 border border-[#e2e8f0] rounded-lg" placeholder="股数(1000)" />
        <select v-model="quick.sell_signal" class="w-full sm:w-auto h-8 px-2 border border-[#e2e8f0] rounded-lg bg-white">
          <option v-for="r in SELL_REASONS" :key="r" :value="r">{{ r }}</option>
        </select>
        <input v-model="quick.buy_date" type="date" class="w-full sm:w-auto h-8 px-2 border border-[#e2e8f0] rounded-lg" title="买入日期" />
        <span class="hidden sm:inline text-slate-400">→</span>
        <input v-model="quick.sell_date" type="date" class="w-full sm:w-auto h-8 px-2 border border-[#e2e8f0] rounded-lg" title="卖出日期" />
        <button @click="submitQuickTrade" class="col-span-2 sm:col-span-1 w-full sm:w-auto h-8 px-3 rounded-lg bg-[#2563eb] text-white font-bold hover:bg-[#1d4ed8] whitespace-nowrap">+ 记录交易</button>
      </div>
      <div v-if="quickPreview" class="text-xs px-2.5 py-1.5 rounded-lg bg-[#f8fafc] border border-dashed border-slate-300 text-slate-700 font-mono">
        {{ quickPreview }}
      </div>
    </div>

    <!-- Toolbar + Filter Pills + Month + Search -->
    <div class="flex items-center justify-between gap-2 flex-wrap">
      <div class="flex items-center gap-1.5 flex-wrap">
        <button
          v-for="p in jPills"
          :key="p.id"
          @click="jFilter = p.id"
          :class="['px-3 py-1 rounded-full text-xs font-semibold border transition', jFilter === p.id ? 'bg-[#eff6ff] border-[#2563eb] text-[#1d4ed8]' : 'bg-white border-[#e2e8f0] text-slate-600']"
        >
          {{ p.label }} ({{ p.count }})
        </button>
      </div>
      <div class="flex items-center gap-1.5 flex-wrap text-xs">
        <select v-model="jMonth" class="h-7 px-2 border border-[#e2e8f0] rounded-lg bg-white">
          <option value="all">全部月份</option>
          <option v-for="m in monthOptions" :key="m" :value="m">{{ m }}</option>
        </select>
        <input v-model="jSearch" class="w-32 h-7 px-2 border border-[#e2e8f0] rounded-lg bg-white" placeholder="搜索代码/名称/原因" />
        <button @click="exportCsv" class="h-7 px-2.5 rounded-lg bg-white border border-[#e2e8f0] text-slate-700 font-semibold hover:bg-slate-50">📥 导出 CSV</button>
        <button
          v-if="trades.length"
          @click="$emit('ai-journal', { stats, trades: trades.slice(0, 30) })"
          class="h-7 px-2.5 rounded-lg bg-gradient-to-r from-[#7c3aed] to-[#2563eb] text-white font-bold hover:opacity-90 whitespace-nowrap"
        >
          🤖 AI 复盘教练
        </button>
      </div>
    </div>

    <!-- Empty -->
    <div v-if="!trades.length" class="bg-white rounded-xl p-10 text-center text-slate-400 border border-slate-200 text-sm">
      暂无交易复盘记录，可在「我的持仓」点「💰 卖出」自动记账，或点上方「+ 补录交易」。
    </div>

    <!-- Desktop Table View (1:1 identical 8 columns to chan-chrome-ext) -->
    <div v-else class="hidden lg:block bg-white rounded-[10px] border border-[#e2e8f0] overflow-x-auto">
      <table class="w-full text-left border-collapse text-xs">
        <thead>
          <tr class="bg-[#f8fafc] text-[#64748b] border-b border-[#e2e8f0] whitespace-nowrap">
            <th class="py-2.5 px-3 font-semibold">#</th>
            <th class="py-2.5 px-3 font-semibold">股票</th>
            <th class="py-2.5 px-3 font-semibold">买 / 卖日期</th>
            <th class="py-2.5 px-3 font-semibold">买入价 → 卖出价</th>
            <th class="py-2.5 px-3 font-semibold">股数 / 买入额</th>
            <th class="py-2.5 px-3 font-semibold text-right">盈亏比例</th>
            <th class="py-2.5 px-3 font-semibold text-right">盈亏金额(元)</th>
            <th class="py-2.5 px-3 font-semibold">卖出原因</th>
            <th class="py-2.5 px-3 font-semibold text-left sticky right-0 z-20 bg-[#f8fafc] shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]">操作</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-100">
          <tr v-for="(t, idx) in filteredTrades" :key="t.id" @click="$emit('open-kline', t)" class="hover:bg-slate-50/80 cursor-pointer border-l-4" :class="t.pnl_pct >= 0 ? 'border-l-[#dc2626]' : 'border-l-[#059669]'">
            <td class="py-2.5 px-3 text-slate-400 font-mono">{{ idx + 1 }}</td>
            <td class="py-2.5 px-3 whitespace-nowrap">
              <div class="flex items-center gap-1">
                <span class="font-bold text-[13px] text-slate-900">{{ t.name }}</span>
                <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(t.code).cls]">{{ getBoardTag(t.code).label }}</span>
                <span v-if="t.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ t.industry }}</span>
              </div>
              <div class="text-[11px] font-mono text-slate-400">{{ t.code }}</div>
            </td>
            <td class="py-2.5 px-3 whitespace-nowrap">
              <div class="text-slate-800">{{ (t.buy_date || '--').slice(5) }} → {{ (t.sell_date || '--').slice(5) }}</div>
              <div class="text-[11px] text-slate-400" v-if="calcTradingDays(t.buy_date, t.sell_date)">持{{ calcTradingDays(t.buy_date, t.sell_date) }}天</div>
            </td>
            <td class="py-2.5 px-3 whitespace-nowrap font-mono">
              {{ t.buy_price.toFixed(2) }} → <strong :class="t.pnl_pct >= 0 ? 'text-up' : 'text-down'">{{ t.sell_price.toFixed(2) }}</strong>
            </td>
            <td class="py-2.5 px-3 whitespace-nowrap font-mono">
              <div>{{ t.shares ? `${t.shares.toLocaleString()} 股` : '--' }}</div>
              <div class="text-[11px] text-slate-400" v-if="t.shares && t.buy_price">{{ ((t.buy_price * t.shares) / 10000).toFixed(2) }} 万</div>
            </td>
            <td class="py-2.5 px-3 text-right font-mono font-bold whitespace-nowrap" :class="t.pnl_pct >= 0 ? 'text-up' : 'text-down'">
              {{ fmtPct(t.pnl_pct) }}
            </td>
            <td class="py-2.5 px-3 text-right font-mono font-bold whitespace-nowrap" :class="t.pnl_amount >= 0 ? 'text-up' : 'text-down'">
              {{ t.shares ? `${fmtAmt(t.pnl_amount)} 元` : '--' }}
            </td>
            <td class="py-2.5 px-3 whitespace-nowrap">
              <span v-if="t.sell_signal" class="px-2 py-0.5 rounded text-[11px] font-semibold" :class="t.sell_signal.includes('止损') ? 'bg-[#fef2f2] text-[#dc2626] border border-[#fecaca]' : t.sell_signal.includes('止盈') ? 'bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0]' : 'bg-[#f1f5f9] text-[#475569] border border-[#cbd5e1]'">
                {{ t.sell_signal }}
              </span>
              <span v-else-if="t.note" class="text-[11px] text-slate-500">{{ t.note }}</span>
              <span v-else class="text-slate-300">--</span>
            </td>
            <td class="py-2.5 px-3 text-left whitespace-nowrap space-x-1 sticky right-0 z-10 bg-white shadow-[-6px_0_10px_-4px_rgba(15,23,42,0.08)]" @click.stop>
              <button @click="$emit('open-kline', t)" class="px-2.5 py-1 rounded-md bg-[#2563eb] text-white hover:bg-[#1d4ed8] font-semibold">📊 K线</button>
              <button @click="openForm(t)" class="px-2.5 py-1 rounded-md bg-white border border-[#e2e8f0] text-slate-700 hover:bg-slate-50">编辑</button>
              <button @click="$emit('delete-trade', t.id)" class="px-2.5 py-1 rounded-md bg-white border border-[#e2e8f0] text-slate-600 hover:text-red-600 hover:border-red-200">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Mobile Card View -->
    <div v-if="filteredTrades.length" class="lg:hidden grid grid-cols-1 sm:grid-cols-2 gap-2.5">
      <div
        v-for="(t, idx) in filteredTrades"
        :key="t.id"
        @click="$emit('open-kline', t)"
        class="bg-white rounded-xl p-3 border border-[#e2e8f0] border-l-4 space-y-2 active:bg-slate-50"
        :class="t.pnl_pct >= 0 ? 'border-l-[#dc2626]' : 'border-l-[#059669]'"
      >
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-1 flex-wrap">
              <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 font-bold">{{ idx + 1 }}</span>
              <span class="font-bold text-[14px] text-slate-900">{{ t.name }}</span>
              <span :class="['text-[10px] px-1 rounded font-bold', getBoardTag(t.code).cls]">{{ getBoardTag(t.code).label }}</span>
              <span v-if="t.industry" class="text-[10px] px-1.5 py-0.5 rounded bg-[#f1f5f9] text-[#475569]">{{ t.industry }}</span>
            </div>
            <div class="text-[11px] text-slate-500 mt-1 font-mono">
              {{ t.code }} · {{ (t.buy_date || '--').slice(5) }} → {{ (t.sell_date || '--').slice(5) }}<span v-if="calcTradingDays(t.buy_date, t.sell_date)"> · 持{{ calcTradingDays(t.buy_date, t.sell_date) }}天</span>
            </div>
          </div>
          <div class="text-right font-mono font-bold shrink-0" :class="t.pnl_pct >= 0 ? 'text-up' : 'text-down'">
            <div class="text-[15px] leading-tight">{{ fmtPct(t.pnl_pct) }}</div>
            <div class="text-xs">{{ fmtAmt(t.pnl_amount) }}元</div>
          </div>
        </div>
        <div class="flex items-center justify-between gap-2 text-[11px] text-slate-600 font-mono bg-[#f8fafc] rounded-lg px-2.5 py-1.5">
          <span>买 {{ t.buy_price.toFixed(2) }} → 卖 <strong :class="t.pnl_pct >= 0 ? 'text-up' : 'text-down'">{{ t.sell_price.toFixed(2) }}</strong></span>
          <span>{{ t.shares }}股</span>
        </div>
        <div v-if="t.sell_signal || t.note" class="flex flex-wrap items-center gap-1.5">
          <span v-if="t.sell_signal" class="px-2 py-0.5 rounded text-[11px] font-semibold" :class="t.sell_signal.includes('止损') ? 'bg-[#fef2f2] text-[#dc2626] border border-[#fecaca]' : t.sell_signal.includes('止盈') ? 'bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0]' : 'bg-[#f1f5f9] text-[#475569] border border-[#cbd5e1]'">
            {{ t.sell_signal }}
          </span>
          <span v-if="t.note" class="text-[11px] text-slate-500">{{ t.note }}</span>
        </div>
        <div class="pt-1 flex items-center gap-1.5" @click.stop>
          <button @click="$emit('open-kline', t)" class="flex-1 py-1.5 rounded-lg bg-[#2563eb] text-white text-xs font-semibold">📊 K线</button>
          <button @click="openForm(t)" class="flex-1 py-1.5 rounded-lg bg-white border border-[#e2e8f0] text-slate-700 text-xs">编辑</button>
          <button @click="$emit('delete-trade', t.id)" class="px-3 py-1.5 rounded-lg bg-white border border-red-200 text-red-600 text-xs">删除</button>
        </div>
      </div>
    </div>

    <!-- Add / Edit Trade Modal -->
    <div v-if="showModal" class="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4" @click.self="showModal = false">
      <div class="bg-white rounded-2xl w-full max-w-md p-4 space-y-3 shadow-xl">
        <div class="flex items-center justify-between">
          <h3 class="font-bold text-sm text-slate-900">{{ form.id ? '编辑复盘记录' : '补录交易复盘' }}</h3>
          <button @click="showModal = false" class="text-slate-400 hover:text-slate-700 text-lg">×</button>
        </div>
        <div class="grid grid-cols-2 gap-2 text-xs">
          <div>
            <label class="text-slate-500 block mb-1">股票代码 *</label>
            <input v-model="form.code" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" placeholder="如 002292" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">股票名称</label>
            <input v-model="form.name" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" placeholder="如 奥飞娱乐" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">买入日期</label>
            <input v-model="form.buy_date" type="date" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">卖出日期</label>
            <input v-model="form.sell_date" type="date" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">买入价 *</label>
            <input v-model.number="form.buy_price" type="number" step="0.001" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">卖出价 *</label>
            <input v-model.number="form.sell_price" type="number" step="0.001" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">股数</label>
            <input v-model.number="form.shares" type="number" step="100" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" />
          </div>
          <div>
            <label class="text-slate-500 block mb-1">买入信号</label>
            <input v-model="form.buy_signal" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" placeholder="三买/二买高胜率" />
          </div>
          <div class="col-span-2">
            <label class="text-slate-500 block mb-1">卖出信号 / 复盘总结</label>
            <input v-model="form.note" class="w-full border border-slate-300 rounded-lg px-2.5 py-1.5" placeholder="记录执行纪律、卖点或教训" />
          </div>
        </div>
        <div class="flex justify-end gap-2 pt-1">
          <button @click="showModal = false" class="px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 text-xs">取消</button>
          <button @click="submitForm" class="px-4 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700">保存到云端</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { api, type TradeRecord } from '../services/api';
import { calcTradingDays, fmtAmt, fmtPct, getBoardTag, todayStr } from '../utils/chan';

const SELL_REASONS = ['顶背驰止盈', '峰值回撤止盈', '-8%硬止损', '破中枢止损', '3日未盈换股', '手动止盈', '手动止损', '调仓换股'];

const props = defineProps<{ trades: TradeRecord[] }>();
const emit = defineEmits<{
  (e: 'save-trade', t: Partial<TradeRecord>): void;
  (e: 'delete-trade', id: string): void;
  (e: 'open-kline', t: TradeRecord): void;
  (e: 'ai-journal', payload: { stats: Record<string, unknown>; trades: TradeRecord[] }): void;
}>();

const jFilter = ref<'all' | 'win' | 'loss'>('all');
const jMonth = ref('all');
const jSearch = ref('');

// Inline quick trade backfill
const quick = reactive({
  code: '',
  name: '',
  industry: '',
  buy_price: undefined as number | undefined,
  sell_price: undefined as number | undefined,
  shares: undefined as number | undefined,
  buy_date: todayStr(),
  sell_date: todayStr(),
  sell_signal: '手动止盈',
});
const quickHits = ref<any[]>([]);
const showQuickDrop = ref(false);

async function onQuickCodeInput() {
  const q = quick.code.trim();
  if (!q) { quickHits.value = []; return; }
  const res = await api.searchStocks(q, 8).catch(() => ({ items: [] }));
  quickHits.value = res.items || [];
  showQuickDrop.value = true;
}

function pickQuickCode(s: any) {
  quick.code = s.code;
  quick.name = s.name;
  quick.industry = s.ind || '';
  showQuickDrop.value = false;
}

const quickPreview = computed(() => {
  const bp = Number(quick.buy_price) || 0;
  const sp = Number(quick.sell_price) || 0;
  const sh = Number(quick.shares) || 0;
  if (bp <= 0 || sp <= 0) return '';
  const pct = ((sp - bp) / bp) * 100;
  const amt = (sp - bp) * sh;
  return `预览：买入额 ¥${(bp * sh).toFixed(0)} → 卖出额 ¥${(sp * sh).toFixed(0)} · 盈亏 ${fmtPct(pct)} (¥${fmtAmt(amt)})`;
});

async function submitQuickTrade() {
  if (!quick.code.trim() || !quick.buy_price || !quick.sell_price) return;
  let code = quick.code.trim();
  let name = quick.name;
  let industry = quick.industry;
  if (!/^\d{6}$/.test(code) || !name) {
    const eng = getChanEngine() as any;
    const hits = (await eng?.searchStocks?.(code, 1)) || [];
    if (hits[0]) {
      code = hits[0].code;
      name = hits[0].name;
      industry = hits[0].ind || '';
    }
  }
  emit('save-trade', {
    code,
    name: name || code,
    industry,
    buy_date: quick.buy_date,
    sell_date: quick.sell_date,
    buy_price: Number(quick.buy_price),
    sell_price: Number(quick.sell_price),
    shares: Number(quick.shares) || 0,
    sell_signal: quick.sell_signal,
  });
  Object.assign(quick, { code: '', name: '', industry: '', buy_price: undefined, sell_price: undefined, shares: undefined });
}

const monthOptions = computed(() => {
  const set = new Set<string>();
  for (const t of props.trades) {
    const m = String(t.sell_date || '').slice(0, 7);
    if (/^\d{4}-\d{2}$/.test(m)) set.add(m);
  }
  return [...set].sort().reverse();
});

const jPills = computed(() => [
  { id: 'all' as const, label: '全部', count: props.trades.length },
  { id: 'win' as const, label: '盈利单', count: props.trades.filter((t) => t.pnl_pct > 0).length },
  { id: 'loss' as const, label: '亏损单', count: props.trades.filter((t) => t.pnl_pct <= 0).length },
]);

const filteredTrades = computed(() => {
  const kw = jSearch.value.trim().toLowerCase();
  return props.trades
    .filter((t) => (jFilter.value === 'win' ? t.pnl_pct > 0 : jFilter.value === 'loss' ? t.pnl_pct <= 0 : true))
    .filter((t) => jMonth.value === 'all' || String(t.sell_date || '').startsWith(jMonth.value))
    .filter((t) => !kw || t.code.includes(kw) || t.name.toLowerCase().includes(kw) || (t.sell_signal || '').toLowerCase().includes(kw) || (t.note || '').toLowerCase().includes(kw));
});

const stats = computed(() => {
  const list = props.trades;
  const total = list.length;
  const wins = list.filter((t) => t.pnl_pct > 0);
  const losses = list.filter((t) => t.pnl_pct <= 0);
  const totalAmt = list.reduce((s, t) => s + (Number(t.pnl_amount) || 0), 0);
  const totalCap = list.reduce((s, t) => s + (Number(t.buy_price) || 0) * (Number(t.shares) || 0), 0);
  const totalCapWan = (totalCap / 10000).toFixed(2);
  const avgPct = total ? list.reduce((s, t) => s + (Number(t.pnl_pct) || 0), 0) / total : 0;
  const avgWin = wins.length ? wins.reduce((s, t) => s + t.pnl_pct, 0) / wins.length : 0;
  const avgLoss = losses.length ? Math.abs(losses.reduce((s, t) => s + t.pnl_pct, 0) / losses.length) : 0;
  const rr = avgLoss > 0 ? (avgWin / avgLoss).toFixed(2) : wins.length ? '∞' : '--';
  const sortedByPct = [...list].sort((a, b) => b.pnl_pct - a.pnl_pct);
  const best = sortedByPct[0] || null;
  const worst = sortedByPct.length ? sortedByPct[sortedByPct.length - 1] : null;
  return {
    total,
    wins: wins.length,
    losses: losses.length,
    winRate: total ? (wins.length / total) * 100 : 0,
    totalAmt,
    totalCapWan,
    avgPct,
    avgWin,
    avgLoss,
    rr,
    best,
    worst,
  };
});

const showModal = ref(false);
const form = reactive<Partial<TradeRecord>>({
  id: '',
  code: '',
  name: '',
  buy_date: todayStr(),
  sell_date: todayStr(),
  buy_price: 0,
  sell_price: 0,
  shares: 1000,
  buy_signal: '',
  sell_signal: '',
  note: '',
});

function openForm(t?: TradeRecord) {
  if (t) {
    Object.assign(form, t);
  } else {
    Object.assign(form, { id: '', code: '', name: '', buy_date: todayStr(), sell_date: todayStr(), buy_price: 0, sell_price: 0, shares: 1000, buy_signal: '', sell_signal: '', note: '' });
  }
  showModal.value = true;
}

function submitForm() {
  if (!form.code || !form.buy_price || !form.sell_price) return;
  emit('save-trade', { ...form });
  showModal.value = false;
}

function exportCsv() {
  const header = ['代码', '名称', '买入日期', '卖出日期', '持股交易日', '买入价', '卖出价', '股数', '盈亏%', '盈亏金额', '买入信号', '卖出信号', '笔记'];
  const rows = props.trades.map((t) => [
    t.code,
    t.name,
    t.buy_date,
    t.sell_date,
    calcTradingDays(t.buy_date, t.sell_date) || '',
    t.buy_price,
    t.sell_price,
    t.shares,
    t.pnl_pct,
    t.pnl_amount,
    t.buy_signal,
    t.sell_signal,
    (t.note || '').replace(/,/g, '，'),
  ]);
  const csv = '\uFEFF' + [header, ...rows].map((r) => r.join(',')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `chan_trades_${todayStr()}.csv`;
  a.click();
}
</script>
