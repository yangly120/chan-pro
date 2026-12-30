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
            <li><strong>🟢 绿灯多头窗口</strong>：上证指数处于 <code>MA5 &gt; MA20 &gt; MA60</code> 多头排列且全市场情绪偏暖，配合强势行业板块与「🏆 V3.3 高胜率·纯三买」开仓（1,988 股 × 126 行业 15 个月实测：胜率 <strong>69.35%</strong>，笔均 <strong>+1.56%</strong>）。</li>
            <li><strong>🟡 黄灯震荡（非多头窗口）</strong>：轻仓 ≤2~3 成，慎开新仓，严禁追高。</li>
            <li><strong>🔴 红灯休战预警</strong>：上证与科创50双破中枢下沿，严控仓位、以卖出防守为主。</li>
          </ul>
        </div>

        <div class="bg-blue-50 border border-blue-200 rounded-xl p-3">
          <div class="font-extrabold text-blue-900 mb-1">2. V3.3 三类买点与「🏆 高胜率精选」核心条件</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>三买（核心主力）</strong>：要求 30 分钟 <code>MA20 &gt; MA60 &gt; MA120</code> 均线多头排列 + 贴近中枢上沿(≤8%) + <code>KDJ-J 50~85</code> + <code>BOLL 50%~85%</code>，含金量最高。</li>
            <li><strong>强二买（中枢之上·强势）</strong>：同样要求均线多头排列 + <code>KDJ-J ≤ 85</code> + MACD 红柱；已彻底剔除低胜率弱势二买与 30/15 分钟一买。</li>
            <li><strong>一买（底背驰转折）</strong>：仅限<strong>日线大级别</strong>参考，30 分钟级别已彻底剔除。</li>
          </ul>
        </div>

        <div class="bg-red-50 border border-red-200 rounded-xl p-3">
          <div class="font-extrabold text-red-900 mb-1">3. 持仓卖点与 V3.3 铁血出场纪律（-6% / +3% / +8%不封顶）</div>
          <ul class="list-disc pl-4 space-y-1">
            <li><strong>🔴 -6% 短线硬止损 / 破中枢下沿</strong>：30分/15分亏损达 -6%（日线 -8%）或跌破防守位果断止损，绝不扛单补仓。</li>
            <li><strong>🛡️ +3% 浮盈保本线</strong>：浮盈触及 +3% 后，止损位上移至成本 +0.5% 保本，杜绝赚过钱再亏回去。</li>
            <li><strong>🚀 +8% 不封顶移动止盈 / 🔴 顶背驰一卖</strong>：涨超 +8% 不设硬封顶，从最高点回撤 5% 或出现红标顶背驰一卖再止盈，吃满主升浪。</li>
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
