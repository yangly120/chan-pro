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

    <!-- Analytics Dashboard: Equity Curve + Signal Win-Rate Diagnostics -->
    <div v-if="trades.length" class="grid grid-cols-1 lg:grid-cols-12 gap-3">
      <!-- Left: Lightweight Interactive SVG Cumulative Equity Curve -->
      <div class="lg:col-span-7 bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark flex flex-col">
        <div class="flex items-center justify-between gap-2 mb-2">
          <div>
            <h3 class="text-xs font-bold text-slate-800 dark:text-slate-100">📈 账户累计收益曲线</h3>
            <p class="text-[11px] text-slate-400">按平仓时间先后累计，悬停或点击圆点查看每笔贡献</p>
          </div>
          <div class="inline-flex rounded-lg bg-slate-100 dark:bg-slate-800 p-0.5 text-[11px] font-semibold shrink-0">
            <button
              @click="curveMode = 'amt'"
              :class="['px-2 sm:px-2.5 py-1 rounded-md transition whitespace-nowrap', curveMode === 'amt' ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-sm' : 'text-slate-500 dark:text-slate-400']"
            >累计金额</button>
            <button
              @click="curveMode = 'pct'"
              :class="['px-2 sm:px-2.5 py-1 rounded-md transition whitespace-nowrap', curveMode === 'pct' ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-sm' : 'text-slate-500 dark:text-slate-400']"
            >累计复利</button>
          </div>
        </div>
        <div class="relative w-full h-[210px] sm:h-[230px] select-none" @mouseleave="hoverEqIdx = null">
          <svg v-if="equityChart.points.length" viewBox="0 0 600 220" preserveAspectRatio="none" class="w-full h-full overflow-visible">
            <defs>
              <linearGradient id="eqAreaGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" :stop-color="equityChart.lineCol" stop-opacity="0.24" />
                <stop offset="100%" :stop-color="equityChart.lineCol" stop-opacity="0.01" />
              </linearGradient>
            </defs>
            <!-- Horizontal grid lines + Y-axis labels -->
            <g v-for="(tk, i) in equityChart.yTicks" :key="`yt_${i}`">
              <line x1="52" x2="588" :y1="tk.y" :y2="tk.y" :stroke="dark ? '#1e293b' : '#f1f5f9'" stroke-dasharray="3,3" stroke-width="1" />
              <text x="46" :y="tk.y + 3" text-anchor="end" :fill="dark ? '#94a3b8' : '#64748b'" font-size="10" class="num-tabular">{{ tk.label }}</text>
            </g>
            <!-- Zero baseline -->
            <line x1="52" x2="588" :y1="equityChart.zeroY" :y2="equityChart.zeroY" :stroke="dark ? '#475569' : '#94a3b8'" stroke-dasharray="4,3" stroke-width="1" opacity="0.65" />
            <!-- Area & Line -->
            <path :d="equityChart.areaPath" fill="url(#eqAreaGrad)" />
            <path :d="equityChart.linePath" fill="none" :stroke="equityChart.lineCol" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />
            <!-- Active hover crosshair -->
            <line
              v-if="hoverEqIdx !== null && equityChart.points[hoverEqIdx]"
              :x1="equityChart.points[hoverEqIdx].x"
              :x2="equityChart.points[hoverEqIdx].x"
              y1="14"
              y2="190"
              :stroke="dark ? '#64748b' : '#94a3b8'"
              stroke-dasharray="3,3"
              stroke-width="1"
            />
            <!-- Data points (with generous hit target) -->
            <g v-for="(pt, idx) in equityChart.points" :key="`ep_${idx}`">
              <circle
                :cx="pt.x"
                :cy="pt.y"
                :r="hoverEqIdx === idx ? 5 : 3"
                :fill="equityChart.lineCol"
                :stroke="dark ? '#0f172a' : '#ffffff'"
                stroke-width="1.5"
              />
              <circle
                :cx="pt.x"
                :cy="pt.y"
                r="14"
                fill="transparent"
                class="cursor-pointer"
                @mouseenter="hoverEqIdx = idx"
                @click="hoverEqIdx = idx"
              />
            </g>
            <!-- X-axis sparse labels -->
            <text
              v-for="(xl, i) in equityChart.xLabels"
              :key="`xl_${i}`"
              :x="xl.x"
              y="208"
              text-anchor="middle"
              :fill="dark ? '#94a3b8' : '#64748b'"
              font-size="10"
            >{{ xl.label }}</text>
          </svg>
          <!-- Floating Tooltip -->
          <div
            v-if="hoverEqIdx !== null && equityChart.points[hoverEqIdx]"
            class="absolute top-1.5 left-14 z-10 pointer-events-none rounded-lg border px-2.5 py-1.5 text-[11px] shadow-md backdrop-blur-sm num-tabular"
            :class="dark ? 'bg-slate-900/95 border-slate-700 text-slate-100' : 'bg-white/95 border-slate-200 text-slate-800'"
          >
            <template v-if="equityChart.points[hoverEqIdx].trade">
              <div class="font-bold">
                {{ equityChart.points[hoverEqIdx].trade!.name }} ({{ equityChart.points[hoverEqIdx].trade!.code }}) · {{ equityChart.points[hoverEqIdx].trade!.sell_date }}
              </div>
              <div>
                单笔：<b :class="equityChart.points[hoverEqIdx].trade!.pnl_pct >= 0 ? 'text-up' : 'text-down'">
                  {{ fmtPct(equityChart.points[hoverEqIdx].trade!.pnl_pct) }} ({{ fmtAmt(equityChart.points[hoverEqIdx].trade!.pnl_amount) }}元)
                </b>
              </div>
              <div>
                累计{{ curveMode === 'amt' ? '净盈亏' : '复利' }}：<b>{{ curveMode === 'amt' ? `¥${fmtAmt(equityChart.points[hoverEqIdx].val)}` : fmtPct(equityChart.points[hoverEqIdx].val) }}</b>
              </div>
            </template>
            <template v-else>
              <div class="font-bold">初始基准</div>
              <div>累计：<b>{{ curveMode === 'amt' ? '¥0' : '0.00%' }}</b></div>
            </template>
          </div>
        </div>
      </div>

      <!-- Right: Signal / Exit Reason Win-Rate Diagnosis -->
      <div class="lg:col-span-5 bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark flex flex-col justify-between">
        <div>
          <div class="flex items-center justify-between gap-2 mb-2.5">
            <div>
              <h3 class="text-xs font-bold text-slate-800 dark:text-slate-100">🎯 分信号 / 卖出原因胜率诊断</h3>
              <p class="text-[11px] text-slate-400">识别最赚钱与最亏钱的执行动作</p>
            </div>
            <span class="text-[11px] text-slate-400 num-tabular">均持 {{ stats.avgHoldDays }} 天</span>
          </div>

          <div class="space-y-2 max-h-[195px] overflow-y-auto pr-1">
            <div
              v-for="row in signalBreakdown"
              :key="row.label"
              class="p-2 rounded-xl bg-slate-50/80 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-700/60 text-xs"
            >
              <div class="flex items-center justify-between gap-2">
                <div class="flex items-center gap-1.5 min-w-0">
                  <span class="font-bold text-slate-800 dark:text-slate-100 truncate">{{ row.label }}</span>
                  <span class="text-[10px] px-1.5 py-0.5 rounded-full bg-slate-200/70 dark:bg-slate-700 text-slate-600 dark:text-slate-300 num-tabular shrink-0">{{ row.count }}笔</span>
                </div>
                <div class="flex items-center gap-2 num-tabular shrink-0">
                  <span class="font-bold" :class="row.avgPct >= 0 ? 'text-up' : 'text-down'">均 {{ fmtPct(row.avgPct) }}</span>
                  <span class="text-[11px] font-semibold" :class="row.totalAmt >= 0 ? 'text-up' : 'text-down'">{{ fmtAmt(row.totalAmt) }}元</span>
                </div>
              </div>
              <div class="mt-1.5 flex items-center gap-2">
                <div class="flex-1 h-1.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                  <div
                    class="h-full rounded-full transition-all"
                    :class="row.winRate >= 50 ? 'bg-rose-500' : 'bg-emerald-500'"
                    :style="{ width: `${Math.max(4, row.winRate)}%` }"
                  ></div>
                </div>
                <span class="text-[10px] font-semibold num-tabular text-slate-500 dark:text-slate-400 w-24 text-right">
                  胜率 {{ row.winRate.toFixed(0) }}% · 持{{ row.avgHold }}天
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- TradeZella-style PnL Calendar Heatmap + Discipline Diagnostics -->
    <div v-if="trades.length" class="grid grid-cols-1 lg:grid-cols-12 gap-3">
      <!-- Left: Monthly PnL Calendar -->
      <div class="lg:col-span-7 bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark">
        <div class="flex items-center justify-between gap-2 mb-2.5">
          <div>
            <h3 class="text-xs font-bold text-slate-800 dark:text-slate-100">🗓️ 实盘盈亏月历热力图</h3>
            <p class="text-[11px] text-slate-400">按平仓日汇总每日净盈亏，本月合计 <b :class="calMonthTotal >= 0 ? 'text-up' : 'text-down'">{{ calMonthTotal >= 0 ? '+¥' : '-¥' }}{{ Math.abs(calMonthTotal).toFixed(0) }}</b>（{{ calMonthTrades }}笔）</p>
          </div>
          <div class="flex items-center gap-1 text-xs">
            <button @click="shiftCalMonth(-1)" class="px-2 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 font-bold">‹</button>
            <span class="px-2 font-mono font-bold text-slate-700 dark:text-slate-200">{{ calYm }}</span>
            <button @click="shiftCalMonth(1)" class="px-2 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 font-bold">›</button>
          </div>
        </div>
        <div class="grid grid-cols-7 gap-1 text-center text-[10px] font-semibold text-slate-400 mb-1">
          <span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span><span>日</span>
        </div>
        <div class="grid grid-cols-7 gap-1">
          <div
            v-for="(cell, idx) in calCells"
            :key="idx"
            :title="cell.day ? (cell.count ? `${cell.date}：${cell.count}笔，净盈亏 ${cell.amt >= 0 ? '+' : ''}${cell.amt.toFixed(0)}元 (${cell.names})` : `${cell.date}：无平仓`) : ''"
            :class="[
              'h-12 rounded-lg p-1 flex flex-col justify-between border text-left transition',
              !cell.day ? 'border-transparent bg-transparent' :
              cell.count === 0 ? 'border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30' :
              cell.amt >= 0 ? 'border-rose-200 dark:border-rose-900/60 bg-rose-50/90 dark:bg-rose-950/40' :
              'border-emerald-200 dark:border-emerald-900/60 bg-emerald-50/90 dark:bg-emerald-950/40'
            ]"
          >
            <div v-if="cell.day" class="flex items-center justify-between text-[10px]">
              <span class="font-mono text-slate-500 dark:text-slate-400">{{ cell.day }}</span>
              <span v-if="cell.count" class="text-[9px] text-slate-400">{{ cell.count }}笔</span>
            </div>
            <div v-if="cell.count" class="text-[10px] font-mono font-bold truncate" :class="cell.amt >= 0 ? 'text-up' : 'text-down'">
              {{ cell.amt >= 0 ? '+' : '' }}{{ Math.round(cell.amt) }}
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Discipline Diagnostics -->
      <div class="lg:col-span-5 bg-white dark:bg-[#0f172a] rounded-2xl p-3.5 border border-slate-200/80 dark:border-slate-800 shadow-card dark:shadow-card-dark flex flex-col justify-between">
        <div>
          <div class="flex items-center justify-between gap-2 mb-2.5">
            <div>
              <h3 class="text-xs font-bold text-slate-800 dark:text-slate-100">🧠 执行纪律诊断（按纪律 vs 违纪）</h3>
              <p class="text-[11px] text-slate-400">编辑交易可打纪律标签，量化“乱操作”的代价</p>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-2 mb-2.5">
            <div class="p-2.5 rounded-xl bg-blue-50/70 dark:bg-blue-950/30 border border-blue-200/70 dark:border-blue-900/50">
              <div class="text-[11px] font-semibold text-blue-700 dark:text-blue-300">✅ 按纪律执行</div>
              <div class="text-sm font-extrabold font-mono mt-0.5" :class="disciplineSummary.goodAmt >= 0 ? 'text-up' : 'text-down'">
                {{ disciplineSummary.goodCount ? `${disciplineSummary.goodAmt >= 0 ? '+¥' : '-¥'}${Math.abs(disciplineSummary.goodAmt).toFixed(0)}` : '--' }}
              </div>
              <div class="text-[10px] text-slate-500 mt-0.5">{{ disciplineSummary.goodCount }} 笔 · 胜率 {{ disciplineSummary.goodWr }}%</div>
            </div>
            <div class="p-2.5 rounded-xl bg-amber-50/70 dark:bg-amber-950/30 border border-amber-200/70 dark:border-amber-900/50">
              <div class="text-[11px] font-semibold text-amber-700 dark:text-amber-300">⚠️ 违纪/情绪操作</div>
              <div class="text-sm font-extrabold font-mono mt-0.5" :class="disciplineSummary.badAmt >= 0 ? 'text-up' : 'text-down'">
                {{ disciplineSummary.badCount ? `${disciplineSummary.badAmt >= 0 ? '+¥' : '-¥'}${Math.abs(disciplineSummary.badAmt).toFixed(0)}` : '--' }}
              </div>
              <div class="text-[10px] text-slate-500 mt-0.5">{{ disciplineSummary.badCount }} 笔 · 胜率 {{ disciplineSummary.badWr }}%</div>
            </div>
          </div>
          <div class="space-y-1.5 max-h-[155px] overflow-y-auto pr-1">
            <div v-for="d in disciplineBreakdown" :key="d.label" class="flex items-center justify-between text-xs px-2.5 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800/60">
              <span class="font-semibold text-slate-700 dark:text-slate-200">{{ d.label }} <span class="text-[10px] text-slate-400">({{ d.count }}笔)</span></span>
              <span class="font-mono font-bold" :class="d.totalAmt >= 0 ? 'text-up' : 'text-down'">{{ d.totalAmt >= 0 ? '+' : '' }}{{ Math.round(d.totalAmt) }}元 · 胜{{ d.winRate.toFixed(0) }}%</span>
            </div>
          </div>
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
        <select v-model="quick.discipline" class="w-full sm:w-auto h-8 px-2 border border-[#e2e8f0] rounded-lg bg-white" title="执行纪律标签">
          <option v-for="d in DISCIPLINE_TAGS" :key="d" :value="d">{{ d }}</option>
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
              <div class="flex items-center gap-1 flex-wrap">
                <span v-if="t.sell_signal" class="px-2 py-0.5 rounded text-[11px] font-semibold" :class="t.sell_signal.includes('止损') ? 'bg-[#fef2f2] text-[#dc2626] border border-[#fecaca]' : t.sell_signal.includes('止盈') ? 'bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0]' : 'bg-[#f1f5f9] text-[#475569] border border-[#cbd5e1]'">
                  {{ t.sell_signal }}
                </span>
                <span v-if="t.discipline" class="px-1.5 py-0.5 rounded text-[10px] font-semibold border" :class="t.discipline.includes('按纪律') || t.discipline.includes('精准') ? 'bg-blue-50 text-blue-700 border-blue-200' : 'bg-amber-50 text-amber-700 border-amber-200'">
                  {{ t.discipline }}
                </span>
                <span v-else-if="!t.sell_signal && t.note" class="text-[11px] text-slate-500">{{ t.note }}</span>
                <span v-else-if="!t.sell_signal" class="text-slate-300">--</span>
              </div>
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
          <div>
            <label class="text-slate-500 block mb-1">卖出原因</label>
            <select v-model="form.sell_signal" class="w-full border border-slate-300 rounded-lg px-2 py-1.5 bg-white">
              <option value="">请选择</option>
              <option v-for="r in SELL_REASONS" :key="r" :value="r">{{ r }}</option>
            </select>
          </div>
          <div>
            <label class="text-slate-500 block mb-1">执行纪律</label>
            <select v-model="form.discipline" class="w-full border border-slate-300 rounded-lg px-2 py-1.5 bg-white">
              <option value="">未标注</option>
              <option v-for="d in DISCIPLINE_TAGS" :key="d" :value="d">{{ d }}</option>
            </select>
          </div>
          <div class="col-span-2">
            <label class="text-slate-500 block mb-1">复盘总结 / 笔记</label>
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

const SELL_REASONS = ['顶背驰一卖', '顶背驰止盈', '峰值回撤止盈', '保本止盈', '-6%硬止损', '-8%硬止损', '破中枢止损', '日线破位止损', '3日未盈换股', '手动止盈', '手动止损', '调仓换股'];
const DISCIPLINE_TAGS = ['✅ 按纪律执行', '🎯 精准止盈', '😅 提前卖飞', '🔥 冲动追高', '💀 死扛未止损'];

const props = defineProps<{ trades: TradeRecord[]; dark?: boolean }>();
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
  discipline: '✅ 按纪律执行',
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
    const res = await api.searchStocks(code, 1).catch(() => ({ items: [] }));
    const hit = res.items?.[0];
    if (hit) {
      code = hit.code;
      name = hit.name;
      industry = hit.ind || '';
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
    discipline: quick.discipline,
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
  const holdDaysArr = list.map((t) => calcTradingDays(t.buy_date, t.sell_date) || 1);
  const avgHoldDays = total ? (holdDaysArr.reduce((s, d) => s + d, 0) / total).toFixed(1) : '--';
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
    avgHoldDays,
    best,
    worst,
  };
});

// Signal / Exit Reason Win-Rate Breakdown
const signalBreakdown = computed(() => {
  const groups = new Map<string, TradeRecord[]>();
  for (const t of props.trades) {
    const key = (t.sell_signal || t.buy_signal || '未分类').trim() || '未分类';
    const arr = groups.get(key) || [];
    arr.push(t);
    groups.set(key, arr);
  }
  return [...groups.entries()]
    .map(([label, arr]) => {
      const count = arr.length;
      const wins = arr.filter((x) => x.pnl_pct > 0).length;
      const avgPct = arr.reduce((s, x) => s + (Number(x.pnl_pct) || 0), 0) / count;
      const totalAmt = arr.reduce((s, x) => s + (Number(x.pnl_amount) || 0), 0);
      const avgHold = (arr.reduce((s, x) => s + (calcTradingDays(x.buy_date, x.sell_date) || 1), 0) / count).toFixed(1);
      return { label, count, winRate: (wins / count) * 100, avgPct, totalAmt, avgHold };
    })
    .sort((a, b) => b.totalAmt - a.totalAmt);
});

// Lightweight SVG Cumulative Equity Curve (zero-dependency)
const curveMode = ref<'amt' | 'pct'>('amt');
const hoverEqIdx = ref<number | null>(null);

const equityChart = computed(() => {
  if (!props.trades.length) {
    return { points: [] as Array<{ x: number; y: number; val: number; label: string; trade: TradeRecord | null }>, linePath: '', areaPath: '', yTicks: [] as Array<{ y: number; label: string }>, xLabels: [] as Array<{ x: number; label: string }>, zeroY: 102, lineCol: '#dc2626' };
  }
  const ordered = [...props.trades].sort((a, b) => String(a.sell_date || '').localeCompare(String(b.sell_date || '')));
  const raw: Array<{ val: number; label: string; trade: TradeRecord | null }> = [{ val: 0, label: '初始', trade: null }];
  let cumAmt = 0;
  let eq = 1.0;
  for (const t of ordered) {
    cumAmt += Number(t.pnl_amount) || 0;
    eq *= 1 + (Number(t.pnl_pct) || 0) / 100;
    raw.push({
      val: curveMode.value === 'amt' ? Number(cumAmt.toFixed(0)) : Number(((eq - 1) * 100).toFixed(2)),
      label: String(t.sell_date || '').slice(5),
      trade: t,
    });
  }
  const vals = raw.map((r) => r.val);
  let minV = Math.min(0, ...vals);
  let maxV = Math.max(0, ...vals);
  if (maxV - minV < 1e-6) {
    maxV += 10;
    minV -= 10;
  } else {
    const pad = (maxV - minV) * 0.12;
    maxV += pad;
    minV -= pad;
  }
  const left = 52;
  const right = 588;
  const top = 14;
  const bottom = 190;
  const w = right - left;
  const h = bottom - top;
  const toY = (v: number) => top + ((maxV - v) / (maxV - minV)) * h;
  const points = raw.map((r, i) => ({
    ...r,
    x: raw.length > 1 ? left + (i / (raw.length - 1)) * w : left + w / 2,
    y: toY(r.val),
  }));
  const linePath = points.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
  const zeroY = toY(0);
  const areaPath =
    points.length > 1
      ? `${linePath} L${points[points.length - 1].x.toFixed(1)},${bottom} L${points[0].x.toFixed(1)},${bottom} Z`
      : '';
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((r) => {
    const v = maxV - r * (maxV - minV);
    const rv = Math.round(v);
    return {
      y: top + r * h,
      label: curveMode.value === 'amt' ? (rv < 0 ? `-¥${Math.abs(rv)}` : `¥${rv}`) : `${v.toFixed(1)}%`,
    };
  });
  const step = Math.max(1, Math.ceil(points.length / 6));
  const xLabels = points
    .filter((_, i) => i === 0 || i === points.length - 1 || i % step === 0)
    .map((p) => ({ x: p.x, label: p.label }));
  const finalVal = vals[vals.length - 1] ?? 0;
  const isDark = Boolean(props.dark);
  const lineCol = finalVal >= 0 ? (isDark ? '#f87171' : '#dc2626') : (isDark ? '#34d399' : '#059669');
  return { points, linePath, areaPath, yTicks, xLabels, zeroY, lineCol };
});

const showModal = ref(false);
// Monthly PnL Calendar state
const calYm = ref(todayStr().slice(0, 7));
function shiftCalMonth(delta: number) {
  const [y, m] = calYm.value.split('-').map(Number);
  const dt = new Date(y, m - 1 + delta, 1);
  calYm.value = `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}`;
}
const calCells = computed(() => {
  const [y, m] = calYm.value.split('-').map(Number);
  const first = new Date(y, m - 1, 1);
  const daysInMonth = new Date(y, m, 0).getDate();
  const startOffset = (first.getDay() + 6) % 7; // Mon=0..Sun=6
  const dayMap: Record<string, { amt: number; count: number; names: string[] }> = {};
  for (const t of props.trades) {
    const d = String(t.sell_date || '').slice(0, 10);
    if (!d.startsWith(calYm.value)) continue;
    if (!dayMap[d]) dayMap[d] = { amt: 0, count: 0, names: [] };
    dayMap[d].amt += Number(t.pnl_amount) || 0;
    dayMap[d].count++;
    dayMap[d].names.push(t.name);
  }
  const cells: Array<{ day: number; date: string; amt: number; count: number; names: string }> = [];
  for (let i = 0; i < startOffset; i++) cells.push({ day: 0, date: '', amt: 0, count: 0, names: '' });
  for (let d = 1; d <= daysInMonth; d++) {
    const ds = `${calYm.value}-${String(d).padStart(2, '0')}`;
    const info = dayMap[ds];
    cells.push({ day: d, date: ds, amt: info?.amt || 0, count: info?.count || 0, names: info ? info.names.join('、') : '' });
  }
  return cells;
});
const calMonthTotal = computed(() => calCells.value.reduce((s, c) => s + c.amt, 0));
const calMonthTrades = computed(() => calCells.value.reduce((s, c) => s + c.count, 0));

// Discipline Diagnostics
const disciplineBreakdown = computed(() => {
  const mp: Record<string, { count: number; wins: number; totalAmt: number }> = {};
  for (const t of props.trades) {
    const key = (t.discipline || '').trim() || '未标注';
    if (!mp[key]) mp[key] = { count: 0, wins: 0, totalAmt: 0 };
    mp[key].count++;
    if (t.pnl_pct > 0) mp[key].wins++;
    mp[key].totalAmt += Number(t.pnl_amount) || 0;
  }
  return Object.entries(mp)
    .map(([label, v]) => ({ label, count: v.count, winRate: v.count ? (v.wins / v.count) * 100 : 0, totalAmt: v.totalAmt }))
    .sort((a, b) => b.count - a.count);
});
const disciplineSummary = computed(() => {
  let goodCount = 0, goodWins = 0, goodAmt = 0, badCount = 0, badWins = 0, badAmt = 0;
  for (const t of props.trades) {
    const d = (t.discipline || '').trim();
    if (!d) continue;
    if (d.includes('按纪律') || d.includes('精准')) {
      goodCount++;
      if (t.pnl_pct > 0) goodWins++;
      goodAmt += Number(t.pnl_amount) || 0;
    } else {
      badCount++;
      if (t.pnl_pct > 0) badWins++;
      badAmt += Number(t.pnl_amount) || 0;
    }
  }
  return {
    goodCount, goodAmt, goodWr: goodCount ? Math.round((goodWins / goodCount) * 100) : 0,
    badCount, badAmt, badWr: badCount ? Math.round((badWins / badCount) * 100) : 0,
  };
});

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
  discipline: '',
  note: '',
});

function openForm(t?: TradeRecord) {
  if (t) {
    Object.assign(form, { discipline: '', ...t });
  } else {
    Object.assign(form, { id: '', code: '', name: '', buy_date: todayStr(), sell_date: todayStr(), buy_price: 0, sell_price: 0, shares: 1000, buy_signal: '', sell_signal: '', discipline: '✅ 按纪律执行', note: '' });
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
