<template>
  <div v-if="visible" class="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-3" @click.self="$emit('close')">
    <div class="bg-white rounded-2xl w-full max-w-2xl max-h-[88vh] flex flex-col overflow-hidden shadow-2xl">
      <div class="flex items-center justify-between px-4 py-3 border-b border-slate-200 shrink-0">
        <h3 class="font-extrabold text-sm text-slate-900">📖 缠论 V3.3 实战战法速查</h3>
        <button @click="$emit('close')" class="w-7 h-7 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-600 font-bold">×</button>
      </div>
      <div class="flex-1 overflow-y-auto p-4 space-y-3 text-xs leading-relaxed text-slate-700">
        <div class="bg-emerald-50 border border-emerald-200 rounded-xl p-3">
          <div class="font-extrabold text-emerald-900 mb-1">1. 大盘温度计（先看天气再出门）</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>🟢 绿灯多头窗口</strong>：上证指数处于 <code>MA5 &gt; MA20 &gt; MA60</code> 多头排列且全市场情绪偏暖，可按「🏆 V3.3 高胜率精选」积极开仓（1,988 股 15 个月实测：对称胜率 <strong>58.0%</strong>，配合 +3% 保本线胜率 <strong>70.7%</strong>）。</li>
            <li><strong>🟡 黄灯震荡（非多头窗口）</strong>：轻仓 ≤2~3 成，慎开新仓，严禁追高。</li>
            <li><strong>🔴 红灯休战预警</strong>：上证与科创50双破中枢下沿，严控仓位、以卖出防守为主。</li>
          </ul>
        </div>

        <div class="bg-blue-50 border border-blue-200 rounded-xl p-3">
          <div class="font-extrabold text-blue-900 mb-1">2. V3.3 三类买点与「🏆 高胜率精选」核心条件</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>三买（核心主力）</strong>：要求 30 分钟 <code>MA20 &gt; MA60 &gt; MA120</code> 均线多头排列 + 贴近中枢上沿(≤8%) + <code>KDJ-J 50~85</code> + <code>BOLL 50%~85%</code>，去掉了旧版拖后腿的宽中枢限制。</li>
            <li><strong>二买（中枢之上·强势）</strong>：同样要求均线多头排列 + MACD 红柱；已彻底剔除弱势「中枢之下反弹」。</li>
            <li><strong>一买（底背驰转折）</strong>：仅限<strong>日线大级别</strong>参考，30 分钟级别切勿接飞刀。</li>
          </ul>
        </div>

        <div class="bg-red-50 border border-red-200 rounded-xl p-3">
          <div class="font-extrabold text-red-900 mb-1">3. 持仓卖点与 V3.3 铁血止损纪律</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>🟡 +3% 浮盈保本线（30分短线）</strong>：浮盈触及 +3% 后，止损位上移至成本 +0.5% 保本，杜绝赚过钱再亏回去（日线波段按 +5% 触发）。</li>
            <li><strong>🔴 顶背驰一卖 / 日线顶背驰一卖</strong>：大级别管小级别，出现红标优先减仓或离场。</li>
            <li><strong>🔴 跌破中枢下沿 / -8% 硬止损</strong>：结构走坏果断执行，绝不扛单补仓。</li>
          </ul>
        </div>

        <div class="bg-slate-50 border border-slate-200 rounded-xl p-3">
          <div class="font-extrabold text-slate-900 mb-1">4. 综合评分体系（0~100 分）</div>
          <p>由 <strong>买点结构分 + MA120/DIF/日线共振趋势分 + 行业板块缠论共振分 + MACD/BOLL/量能质量分</strong> 合成；<strong>≥80 分</strong>且带 <strong>🏆 高胜率</strong> 标签为重点优选区，出现 <code>⚠️ 放量分歧</code> / <code>贴上轨</code> / <code>板块顶背驰</code> 时注意控仓不追高。</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{ visible: boolean }>();
defineEmits<{ (e: 'close'): void }>();
</script>
