<template>
  <div
    v-if="visible"
    class="fixed inset-0 z-[60] h-[100dvh] bg-slate-900/50 backdrop-blur-[1px] flex items-start lg:items-center justify-center lg:p-4"
    @click.self="$emit('close')"
  >
    <div
      class="bg-white w-full h-[100dvh] lg:h-auto lg:max-h-[88vh] lg:max-w-3xl lg:rounded-2xl shadow-2xl border-0 lg:border border-slate-200 flex flex-col overflow-hidden"
      style="padding-top: var(--safe-top); padding-bottom: var(--safe-bottom);"
    >
      <!-- Header -->
      <div class="px-4 py-3 border-b border-slate-200 flex items-center justify-between gap-2 bg-gradient-to-r from-[#eff6ff] to-white shrink-0">
        <div class="min-w-0">
          <div class="flex items-center gap-1.5">
            <span class="text-base">🤖</span>
            <h3 class="font-extrabold text-sm sm:text-base text-slate-900 truncate">{{ title || 'AI 缠论参谋报告' }}</h3>
          </div>
          <div v-if="metaText" class="text-[11px] text-slate-500 mt-0.5 truncate">{{ metaText }}</div>
        </div>
        <div class="flex items-center gap-1.5 shrink-0">
          <button
            v-if="text && !loading"
            @click="copyReport"
            class="px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            {{ copied ? '✓ 已复制' : '📋 复制' }}
          </button>
          <button
            v-if="!loading"
            @click="$emit('retry')"
            class="px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-blue-600 hover:bg-blue-50"
          >
            ↻ 重算
          </button>
          <button
            @click="$emit('close')"
            class="px-2.5 py-1 rounded-lg bg-slate-900 lg:bg-white lg:border lg:border-slate-200 text-white lg:text-slate-700 text-xs font-bold lg:font-semibold hover:opacity-90"
          >
            <span class="lg:hidden">← 返回</span>
            <span class="hidden lg:inline">✕ 关闭</span>
          </button>
        </div>
      </div>

      <!-- Body -->
      <div class="flex-1 overflow-y-auto px-4 py-4 text-[13px] leading-relaxed text-slate-800 space-y-3">
        <div v-if="loading && !text" class="py-16 flex flex-col items-center justify-center gap-3 text-slate-500">
          <div class="w-8 h-8 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
          <div class="text-xs font-semibold text-slate-700">{{ loadingText || '正在汇总多级别缠论数据并调用 AI 深度分析...' }}</div>
          <div class="text-[11px] text-slate-400">实时流式连接已建立，思考完成后即刻逐字输出</div>
        </div>

        <div v-else-if="error && !text" class="rounded-xl bg-red-50 border border-red-200 p-4 space-y-2">
          <div class="font-bold text-red-700 text-xs">❌ AI 分析失败</div>
          <div class="text-xs text-red-600 break-all">{{ error }}</div>
          <div v-if="error.includes('API Key')" class="pt-1">
            <button
              @click="$emit('go-settings')"
              class="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700"
            >
              ⚙ 去配置 Gemini / DeepSeek API Key
            </button>
          </div>
        </div>

        <template v-else-if="text">
          <div class="ai-md space-y-2.5" v-html="renderedHtml"></div>
          <div v-if="loading" class="flex items-center gap-2 text-xs text-blue-600 font-medium pt-1">
            <span class="inline-block w-3 h-3 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></span>
            <span>正在实时输出中...</span>
          </div>
          <div v-if="error" class="rounded-lg bg-red-50 border border-red-200 p-2.5 text-xs text-red-600 break-all">
            ❌ 输出中断：{{ error }}
          </div>

          <div v-if="sources && sources.length" class="pt-3 mt-3 border-t border-slate-200">
            <div class="text-[11px] font-bold text-slate-500 mb-1.5">🌐 联网参考来源（Google Search）</div>
            <div class="flex flex-wrap gap-1.5">
              <a
                v-for="(s, idx) in sources"
                :key="idx"
                :href="s.url"
                target="_blank"
                rel="noopener noreferrer"
                class="text-[11px] px-2 py-1 rounded-md bg-slate-100 text-blue-700 hover:bg-blue-50 truncate max-w-[260px]"
              >
                🔗 {{ s.title }}
              </a>
            </div>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';

const props = defineProps<{
  visible: boolean;
  title?: string;
  loading: boolean;
  loadingText?: string;
  text: string;
  error?: string;
  model?: string;
  provider?: string;
  sources?: Array<{ title: string; url: string }>;
}>();

defineEmits<{
  (e: 'close'): void;
  (e: 'retry'): void;
  (e: 'go-settings'): void;
}>();

const copied = ref(false);

const metaText = computed(() => {
  if (!props.model && !props.provider) return '';
  const pName = props.provider === 'gemini' ? 'Google Gemini' : props.provider === 'deepseek' ? 'DeepSeek' : props.provider || '';
  return `${pName}${props.model ? ` · ${props.model}` : ''}`;
});

function escapeHtml(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function inlineFormat(line: string): string {
  let out = escapeHtml(line);
  out = out.replace(/`([^`]+)`/g, '<code class="px-1 py-0.5 rounded bg-slate-100 text-[#1d4ed8] font-mono text-[12px]">$1</code>');
  out = out.replace(/\*\*([^*]+)\*\*/g, '<strong class="font-bold text-slate-900">$1</strong>');
  return out;
}

const renderedHtml = computed(() => {
  if (!props.text) return '';
  const lines = props.text.split(/\r?\n/);
  const html: string[] = [];
  let inList = false;

  const closeList = () => {
    if (inList) {
      html.push('</ul>');
      inList = false;
    }
  };

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) {
      closeList();
      continue;
    }
    if (line === '---' || line === '***') {
      closeList();
      html.push('<hr class="border-slate-200 my-2" />');
      continue;
    }
    const hMatch = line.match(/^(#{1,4})\s+(.+)$/);
    if (hMatch) {
      closeList();
      const lvl = hMatch[1].length;
      const cls =
        lvl <= 2
          ? 'text-[15px] font-extrabold text-slate-900 pt-2 pb-1 border-b border-slate-100'
          : 'text-[13.5px] font-extrabold text-[#1d4ed8] pt-2';
      html.push(`<div class="${cls}">${inlineFormat(hMatch[2])}</div>`);
      continue;
    }
    const bMatch = line.match(/^[-*•]\s+(.+)$/);
    if (bMatch) {
      if (!inList) {
        html.push('<ul class="list-disc pl-5 space-y-1.5">');
        inList = true;
      }
      html.push(`<li>${inlineFormat(bMatch[1])}</li>`);
      continue;
    }
    const nMatch = line.match(/^(\d+)\.\s+(.+)$/);
    if (nMatch) {
      closeList();
      html.push(`<div class="pl-1"><span class="inline-flex items-center justify-center w-4 h-4 rounded-full bg-blue-100 text-blue-700 text-[10px] font-bold mr-1.5">${nMatch[1]}</span>${inlineFormat(nMatch[2])}</div>`);
      continue;
    }
    if (line.startsWith('>')) {
      closeList();
      html.push(`<div class="px-3 py-2 rounded-lg bg-amber-50 border-l-4 border-amber-400 text-xs text-amber-900">${inlineFormat(line.replace(/^>\s*/, ''))}</div>`);
      continue;
    }
    closeList();
    html.push(`<p>${inlineFormat(line)}</p>`);
  }
  closeList();
  return html.join('\n');
});

async function copyReport() {
  try {
    await navigator.clipboard.writeText(props.text);
    copied.value = true;
    setTimeout(() => { copied.value = false; }, 1800);
  } catch {}
}
</script>
