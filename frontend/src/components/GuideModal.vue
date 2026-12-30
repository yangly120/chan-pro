<template>
  <div v-if="visible" class="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-3" @click.self="$emit('close')">
    <div class="bg-white rounded-2xl w-full max-w-2xl max-h-[88vh] flex flex-col overflow-hidden shadow-2xl">
      <div class="flex items-center justify-between px-4 py-3 border-b border-slate-200 shrink-0">
        <h3 class="font-extrabold text-sm text-slate-900">📖 缠论 V3.1 实战战法速查</h3>
        <button @click="$emit('close')" class="w-7 h-7 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-600 font-bold">×</button>
      </div>
      <div class="flex-1 overflow-y-auto p-4 space-y-3 text-xs leading-relaxed text-slate-700">
        <div class="bg-emerald-50 border border-emerald-200 rounded-xl p-3">
          <div class="font-extrabold text-emerald-900 mb-1">1. 大盘温度计（先看天气再出门）</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>🟢 绿灯积极做多</strong>：上证结构在中枢下沿之上且全市场上涨占比 ≥50%，可正常按「🏆 高胜率精选」开仓（2000 股回测胜率 <strong>59.6% / 盈亏比 1.55</strong>）。</li>
            <li><strong>🟡 黄灯震荡/普涨修复</strong>：轻仓 ≤2~3 成，只看 80 分以上高胜率标的，不追高位加速股。</li>
            <li><strong>🔴 红灯休战预警</strong>：上证与科创50双破中枢下沿且市场冰点，严控仓位、以卖出防守为主，暂缓开新仓。</li>
          </ul>
        </div>

        <div class="bg-blue-50 border border-blue-200 rounded-xl p-3">
          <div class="font-extrabold text-blue-900 mb-1">2. 三类买点与「🏆 高胜率精选」核心条件</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>三买（回踩中枢上沿企稳）</strong>：突破宽中枢(≥5%)后回踩不破中枢上沿，配合 MACD 红柱 + BOLL 45%~85% + 非暴量，胜率最高。</li>
            <li><strong>二买（中枢之上·强势）</strong>：次低点较前低抬高 ≥5%、距中枢上沿 ≤15%（防追高）、站稳 MA120 且 MACD 红柱 + BOLL ≤85%。</li>
            <li><strong>一买（底背驰抄底）</strong>：左侧抄底容易买在下跌中继，仅作观察，新手慎用。</li>
            <li><strong>尾盘纪律</strong>：上午只处理卖点/止损，买点尽量在 <strong>14:30 后</strong>确认 K 线成型再动手，避开早盘诱多。</li>
          </ul>
        </div>

        <div class="bg-red-50 border border-red-200 rounded-xl p-3">
          <div class="font-extrabold text-red-900 mb-1">3. 持仓卖点与铁血止损纪律</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>🔴 顶背驰一卖</strong>：股价创新高但 MACD 红柱面积明显萎缩，冲高无力先减仓或止盈。</li>
            <li><strong>🟠 跌破中枢下沿 / 🔴 破防守止损位</strong>：结构走坏说明趋势终结，果断执行止损，绝不扛单补仓。</li>
            <li><strong>仓位建议</strong>：同时持仓控制在 <strong>2~4 只</strong>最易盯盘与风控，单只亏损严格控制在止损位内。</li>
          </ul>
        </div>

        <div class="bg-slate-50 border border-slate-200 rounded-xl p-3">
          <div class="font-extrabold text-slate-900 mb-1">4. 综合评分体系（0~99 分）</div>
          <p>由 <strong>买点结构分 + 多级别日线共振分 + 所属行业板块缠论共振分 + MACD/BOLL/量能质量分</strong> 合成；<strong>≥80 分</strong>且带 <strong>🏆 高胜率</strong> 标签为重点优选区，出现 <code>⚠️ 贴上轨</code> / <code>板块顶背驰</code> 时注意控仓不追高。</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{ visible: boolean }>();
defineEmits<{ (e: 'close'): void }>();
</script>
