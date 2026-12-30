<template>
  <div class="space-y-4 pb-8 w-full">
    <!-- Intraday Cron Monitor Config Card -->
    <div class="bg-white rounded-2xl border border-slate-200 p-4 space-y-4">
      <div class="flex items-center justify-between gap-2 flex-wrap">
        <div>
          <h2 class="text-sm font-extrabold text-slate-900">🔔 盘中自动盯盘与推送提醒（Cloudflare Cron 每 5 分钟）</h2>
          <p class="text-xs text-slate-500 mt-0.5">
            交易日 09:30~11:30、13:00~15:00 云端自动巡检你的持仓卖点与观察池高胜率买点，电脑关机也照常推送。
          </p>
        </div>
        <label class="inline-flex items-center gap-2 cursor-pointer select-none">
          <input type="checkbox" v-model="cfg.enabled" class="w-4 h-4 accent-blue-600" />
          <span class="text-xs font-bold" :class="cfg.enabled ? 'text-blue-600' : 'text-slate-400'">
            {{ cfg.enabled ? '已开启自动推送' : '未开启' }}
          </span>
        </label>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
        <div>
          <label class="block text-slate-600 font-semibold mb-1">推送渠道</label>
          <select v-model="cfg.channel" class="w-full border border-slate-300 rounded-lg px-2.5 py-2 bg-white">
            <option value="wxpusher">微信推送 · WxPusher（开源免费高额度，推荐）</option>
            <option value="serverchan">微信推送 · Server酱 (SCT，免费5条/天)</option>
            <option value="pushplus">微信推送 · PushPlus</option>
            <option value="feishu">飞书群机器人 Webhook</option>
            <option value="dingtalk">钉钉群机器人 Webhook</option>
            <option value="bark">Bark（iOS 推送）</option>
            <option value="webhook">通用自定义 JSON Webhook</option>
          </select>
        </div>

        <template v-if="cfg.channel === 'wxpusher'">
          <div>
            <label class="block text-slate-600 font-semibold mb-1">WxPusher appToken</label>
            <input
              v-model="cfg.token"
              type="password"
              autocomplete="off"
              class="w-full border border-slate-300 rounded-lg px-2.5 py-2 font-mono"
              placeholder="AT_xxxxxxxx（应用管理 → 复制 appToken）"
            />
          </div>
          <div class="md:col-span-2">
            <label class="block text-slate-600 font-semibold mb-1">WxPusher UID（接收人 ID）</label>
            <input
              v-model="cfg.webhook_url"
              type="text"
              autocomplete="off"
              class="w-full border border-slate-300 rounded-lg px-2.5 py-2 font-mono"
              placeholder="UID_xxxxxxxx（扫码关注应用后在「用户管理」复制，多人用逗号隔开）"
            />
          </div>
        </template>

        <div v-else-if="cfg.channel === 'pushplus' || cfg.channel === 'serverchan'">
          <label class="block text-slate-600 font-semibold mb-1">
            {{ cfg.channel === 'pushplus' ? 'PushPlus Token' : 'Server酱 SendKey' }}
          </label>
          <input
            v-model="cfg.token"
            type="password"
            autocomplete="off"
            class="w-full border border-slate-300 rounded-lg px-2.5 py-2 font-mono"
            :placeholder="cfg.channel === 'pushplus' ? '去 pushplus.plus 微信扫码获取 Token' : '填入 SCT... SendKey'"
          />
        </div>

        <div v-else>
          <label class="block text-slate-600 font-semibold mb-1">Webhook / Bark 推送地址</label>
          <input
            v-model="cfg.webhook_url"
            type="url"
            class="w-full border border-slate-300 rounded-lg px-2.5 py-2 font-mono"
            placeholder="https://..."
          />
        </div>

        <div>
          <label class="block text-slate-600 font-semibold mb-1">巡检 K 线级别</label>
          <select v-model="cfg.period" class="w-full border border-slate-300 rounded-lg px-2.5 py-2 bg-white">
            <option value="m30">30 分钟（主力稳健级别，推荐）</option>
            <option value="m15">15 分钟（短线敏捷级别）</option>
          </select>
        </div>

        <div class="grid grid-cols-2 gap-2">
          <div>
            <label class="block text-slate-600 font-semibold mb-1">买点最低评分</label>
            <input v-model.number="cfg.min_score" type="number" min="60" max="95" class="w-full border border-slate-300 rounded-lg px-2.5 py-2" />
          </div>
          <div>
            <label class="block text-slate-600 font-semibold mb-1">同股防刷屏冷却(分)</label>
            <input v-model.number="cfg.cooldown_min" type="number" min="5" max="720" class="w-full border border-slate-300 rounded-lg px-2.5 py-2" />
          </div>
        </div>
      </div>

      <div class="flex items-center gap-4 text-xs flex-wrap">
        <label class="inline-flex items-center gap-1.5 cursor-pointer">
          <input type="checkbox" v-model="cfg.alert_sell" class="accent-blue-600" />
          <span>监控持仓卖点（顶背驰一卖 / 破中枢 / 止损）</span>
        </label>
        <label class="inline-flex items-center gap-1.5 cursor-pointer">
          <input type="checkbox" v-model="cfg.alert_highwin" class="accent-blue-600" />
          <span>监控观察池高胜率买点（🏆 三买/二买）</span>
        </label>
      </div>

      <div class="grid grid-cols-3 sm:flex sm:items-center gap-1.5 sm:gap-2 pt-1">
        <button @click="saveConfig" :disabled="busy" class="px-2 sm:px-4 py-2 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 whitespace-nowrap">
          💾 保存配置
        </button>
        <button @click="sendTest" :disabled="busy" class="px-2 sm:px-3 py-2 rounded-lg bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700 disabled:opacity-50 whitespace-nowrap">
          📨 测试推送
        </button>
        <button @click="runNow" :disabled="busy" class="px-2 sm:px-3 py-2 rounded-lg bg-white border border-slate-300 text-slate-700 text-xs font-semibold hover:bg-slate-50 disabled:opacity-50 whitespace-nowrap">
          🔍 立即巡检
        </button>
        <span v-if="statusMsg" class="col-span-3 sm:col-span-1 text-xs font-medium" :class="statusOk ? 'text-emerald-600' : 'text-red-600'">{{ statusMsg }}</span>
      </div>
    </div>

    <!-- AI Model Settings Card (Gemini Free / DeepSeek / OpenAI-compatible) -->
    <div class="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
      <div class="flex items-center justify-between gap-2 flex-wrap">
        <div>
          <h2 class="text-sm font-extrabold text-slate-900">🤖 AI 缠论参谋大模型配置（持仓诊断 / 单票排雷 / AI 复盘）</h2>
          <p class="text-xs text-slate-500 mt-0.5">
            推荐用 Google 账号在
            <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer" class="text-blue-600 underline">AI Studio</a>
            免费申请 Gemini API Key（无需绑卡，支持联网查公告排雷），也支持 DeepSeek API。
          </p>
        </div>
        <span class="text-[11px] font-bold px-2 py-0.5 rounded-full" :class="aiCfg.api_key ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'">
          {{ aiCfg.api_key ? '已配置 Key' : '未配置' }}
        </span>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
        <div>
          <label class="block text-slate-600 font-semibold mb-1">AI 服务商</label>
          <select v-model="aiCfg.provider" @change="onAiProviderChange" class="w-full border border-slate-300 rounded-lg px-2.5 py-2 bg-white">
            <option value="gemini">Google Gemini（免费额度 + 联网排雷，推荐）</option>
            <option value="deepseek">DeepSeek（中文极强，极低成本）</option>
            <option value="openai">OpenAI 兼容接口（自定义 Base URL）</option>
          </select>
        </div>
        <div>
          <div class="flex items-center justify-between mb-1">
            <label class="text-slate-600 font-semibold">模型选择</label>
            <button type="button" @click="fetchLiveModels" :disabled="aiBusy" class="text-[11px] text-blue-600 hover:underline disabled:opacity-50">
              🔄 拉取账号可用模型
            </button>
          </div>
          <select v-model="selectedModelPreset" @change="onModelPresetChange" class="w-full border border-slate-300 rounded-lg px-2.5 py-2 bg-white">
            <option v-for="m in modelOptions" :key="m.value" :value="m.value">{{ m.label }}</option>
            <option value="__custom__">✏️ 自定义模型名称...</option>
          </select>
          <input
            v-if="selectedModelPreset === '__custom__'"
            v-model="aiCfg.model"
            type="text"
            class="w-full mt-1.5 border border-slate-300 rounded-lg px-2.5 py-1.5 font-mono"
            placeholder="输入自定义模型 ID，如 gemini-3.5-flash-lite"
          />
        </div>
        <div>
          <label class="block text-slate-600 font-semibold mb-1">API Key（安全存于 D1 云库）</label>
          <input
            v-model="aiCfg.api_key"
            type="password"
            autocomplete="off"
            class="w-full border border-slate-300 rounded-lg px-2.5 py-2 font-mono"
            :placeholder="aiCfg.provider === 'gemini' ? 'AIzaSy...' : 'sk-...'"
          />
        </div>
        <div v-if="aiCfg.provider === 'openai'" class="md:col-span-3">
          <label class="block text-slate-600 font-semibold mb-1">自定义 API Base URL</label>
          <input
            v-model="aiCfg.base_url"
            type="url"
            class="w-full border border-slate-300 rounded-lg px-2.5 py-2 font-mono"
            placeholder="https://api.openai.com/v1"
          />
        </div>
      </div>

      <div v-if="aiCfg.provider === 'gemini'" class="flex items-center gap-2 text-xs">
        <label class="inline-flex items-center gap-1.5 cursor-pointer select-none">
          <input type="checkbox" v-model="aiCfg.enable_search" class="accent-blue-600" />
          <span>单票「AI 诊股」时自动开启 Google 联网搜索（排查近期减持/业绩暴雷/重大公告）</span>
        </label>
      </div>

      <div class="flex items-center gap-2 flex-wrap pt-1">
        <button @click="saveAi" :disabled="aiBusy" class="px-4 py-2 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50">
          💾 保存 AI 配置
        </button>
        <button @click="testAi" :disabled="aiBusy" class="px-3 py-2 rounded-lg bg-purple-600 text-white text-xs font-bold hover:bg-purple-700 disabled:opacity-50">
          🤖 测试连通性
        </button>
        <span v-if="aiStatusMsg" class="text-xs font-medium" :class="aiStatusOk ? 'text-emerald-600' : 'text-red-600'">{{ aiStatusMsg }}</span>
      </div>
    </div>

    <!-- Alert Logs Table (D1) -->
    <div class="bg-white rounded-2xl border border-slate-200 p-4">
      <div class="flex items-center justify-between mb-2">
        <h3 class="text-xs font-extrabold text-slate-800">📜 最近云端巡检与推送日志（保留最新 10 条）</h3>
        <button @click="$emit('refresh-logs')" class="text-xs text-blue-600 hover:underline">刷新</button>
      </div>
      <div v-if="!logs.length" class="text-xs text-slate-400 py-4 text-center">暂无推送记录</div>
      <template v-else>
        <!-- Desktop Table -->
        <div class="hidden sm:block overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="text-slate-500 border-b border-slate-200">
                <th class="py-1.5 pr-2">时间(北京)</th>
                <th class="py-1.5 pr-2">标的</th>
                <th class="py-1.5 pr-2">触发信号</th>
                <th class="py-1.5 pr-2">现价</th>
                <th class="py-1.5">状态</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
              <tr v-for="l in logs" :key="l.id">
                <td class="py-1.5 pr-2 font-mono text-[11px] text-slate-400 whitespace-nowrap">{{ fmtBeijingTime(l.created_at) }}</td>
                <td class="py-1.5 pr-2 font-semibold whitespace-nowrap">
                  <div>{{ l.name }}</div>
                  <div class="text-[10px] text-slate-400 font-mono">{{ l.code }}</div>
                </td>
                <td class="py-1.5 pr-4 text-[11px] whitespace-nowrap">{{ l.signal_text }}</td>
                <td class="py-1.5 pr-4 font-mono text-[11px] whitespace-nowrap">{{ l.price ? l.price.toFixed(2) : '--' }}</td>
                <td class="py-1.5 whitespace-nowrap">
                  <span v-if="l.pushed_ok" class="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold">✅ 成功</span>
                  <span v-else class="px-1.5 py-0.5 rounded bg-red-50 text-red-600 text-[11px]" :title="l.error_msg">❌ {{ l.error_msg || '失败' }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <!-- Mobile Stacked Log List -->
        <div class="sm:hidden divide-y divide-slate-100 text-xs">
          <div v-for="l in logs" :key="l.id" class="py-2 space-y-1">
            <div class="flex items-center justify-between gap-2">
              <span class="font-bold text-slate-900">{{ l.name }} <span class="font-mono font-normal text-[11px] text-slate-400">{{ l.code }}</span></span>
              <span class="font-mono text-[11px] text-slate-400">{{ fmtBeijingTime(l.created_at) }}</span>
            </div>
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] text-slate-700 truncate">{{ l.signal_text }}</span>
              <span v-if="l.price" class="font-mono text-[11px] text-slate-500 shrink-0">{{ l.price.toFixed(2) }}</span>
            </div>
            <div>
              <span v-if="l.pushed_ok" class="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 text-[11px] font-semibold">✅ 成功</span>
              <span v-else class="inline-block px-1.5 py-0.5 rounded bg-red-50 text-red-600 text-[11px] break-all">❌ {{ l.error_msg || '失败' }}</span>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- Data Import / Backup & PWA / Lock Controls -->
    <div class="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
      <div class="flex items-center justify-between flex-wrap gap-2">
        <h3 class="text-xs font-extrabold text-slate-800">📦 数据迁移、全屏安装与安全锁</h3>
        <div class="flex items-center gap-1.5 flex-wrap">
          <button v-if="canInstallPwa" @click="$emit('install-pwa')" class="hidden lg:inline-flex px-2.5 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold">📲 安装全屏App</button>
          <button @click="toggleFullscreen" class="px-2.5 py-1.5 rounded-lg bg-slate-100 text-slate-700 text-xs font-semibold">⛶ 全屏切换</button>
          <button @click="downloadBackup" class="px-2.5 py-1.5 rounded-lg bg-slate-100 text-slate-700 text-xs font-semibold">⬇ 导出云端备份</button>
          <button @click="lockLogout" class="px-2.5 py-1.5 rounded-lg bg-red-50 border border-red-200 text-red-600 text-xs font-bold">🔒 锁定退出</button>
        </div>
      </div>
      <div>
        <textarea
          v-model="importText"
          rows="3"
          class="w-full border border-slate-300 rounded-lg p-2 text-xs font-mono"
          placeholder="如需从旧版 Chrome 插件一次性导入持仓/观察池/复盘，粘贴同步码 JSON 点下方「确认导入到 D1 云库」..."
        ></textarea>
        <div class="flex items-center gap-2 mt-1.5">
          <button @click="doImport" :disabled="busy || !importText.trim()" class="px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-bold disabled:opacity-40">
            ⬆ 确认导入到 D1 云库
          </button>
          <span v-if="importMsg" class="text-xs text-blue-600 font-medium">{{ importMsg }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';
import { api, type AiConfig, type AlertConfig, type AlertLog } from '../services/api';
import { todayStr } from '../utils/chan';

const props = defineProps<{
  alertConfig: AlertConfig;
  aiConfig: AiConfig;
  logs: AlertLog[];
  canInstallPwa: boolean;
}>();

const emit = defineEmits<{
  (e: 'updated-config', c: AlertConfig): void;
  (e: 'updated-ai-config', c: AiConfig): void;
  (e: 'refresh-logs'): void;
  (e: 'reloaded'): void;
  (e: 'install-pwa'): void;
}>();

const cfg = reactive<AlertConfig>({ ...props.alertConfig });
watch(() => props.alertConfig, (v) => Object.assign(cfg, v), { deep: true });

const aiCfg = reactive<AiConfig>({ ...props.aiConfig });
watch(() => props.aiConfig, (v) => Object.assign(aiCfg, v), { deep: true });

const aiBusy = ref(false);
const aiStatusMsg = ref('');
const aiStatusOk = ref(true);

const MODEL_PRESETS: Record<string, Array<{ value: string; label: string }>> = {
  gemini: [
    { value: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash-Lite（新账号默认·高配额推荐）' },
    { value: 'gemini-3.5-flash', label: 'Gemini 3.5 Flash（均衡极速）' },
    { value: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash（旧账号兼容）' },
    { value: 'gemini-2.5-pro', label: 'Gemini 2.5 Pro（旧账号深度推理）' },
  ],
  deepseek: [
    { value: 'deepseek-flash', label: 'DeepSeek-V4.1-Flash（极速高性价比·推荐）' },
    { value: 'deepseek-v4-pro', label: 'DeepSeek-V4-Pro（旗舰深度推理·最强）' },
    { value: 'deepseek-v4-flash', label: 'DeepSeek-V4-Flash（兼容别名）' },
  ],
  openai: [
    { value: 'gpt-4o-mini', label: 'GPT-4o mini（高性价比）' },
    { value: 'gpt-4o', label: 'GPT-4o（旗舰全能）' },
    { value: 'o3-mini', label: 'o3-mini（深度推理）' },
  ],
};

const dynamicModels = ref<Record<string, Array<{ value: string; label: string }>>>({});
const modelOptions = computed(() => dynamicModels.value[aiCfg.provider]?.length ? dynamicModels.value[aiCfg.provider] : (MODEL_PRESETS[aiCfg.provider] || MODEL_PRESETS.gemini));
const selectedModelPreset = ref<string>(aiCfg.model || 'gemini-3.5-flash-lite');

function syncPresetSelection() {
  const list = modelOptions.value;
  if (list.some((m) => m.value === aiCfg.model)) {
    selectedModelPreset.value = aiCfg.model;
  } else if (aiCfg.model) {
    selectedModelPreset.value = '__custom__';
  } else {
    selectedModelPreset.value = list[0].value;
    aiCfg.model = list[0].value;
  }
}
syncPresetSelection();
watch(() => props.aiConfig, () => syncPresetSelection(), { deep: true });

function fmtBeijingTime(utcStr?: string): string {
  if (!utcStr) return '--';
  const ms = Date.parse(utcStr.replace(' ', 'T') + (utcStr.endsWith('Z') ? '' : 'Z'));
  if (!Number.isFinite(ms)) return utcStr.slice(5, 16);
  const bj = new Date(ms + 8 * 3600 * 1000);
  return bj.toISOString().slice(5, 16).replace('T', ' ');
}

function onModelPresetChange() {
  if (selectedModelPreset.value !== '__custom__') {
    aiCfg.model = selectedModelPreset.value;
  }
}

function onAiProviderChange() {
  const list = modelOptions.value;
  if (!list.some((m) => m.value === aiCfg.model)) {
    aiCfg.model = list[0].value;
  }
  selectedModelPreset.value = aiCfg.model;
}

async function fetchLiveModels() {
  aiBusy.value = true;
  aiStatusMsg.value = '';
  try {
    const res = await api.listAiModels({ ...aiCfg });
    if (res.ok && res.models.length) {
      dynamicModels.value = { ...dynamicModels.value, [aiCfg.provider]: res.models };
      if (!res.models.some((m) => m.value === aiCfg.model)) {
        aiCfg.model = res.models[0].value;
      }
      selectedModelPreset.value = aiCfg.model;
      aiStatusOk.value = true;
      aiStatusMsg.value = `✅ 已拉取 ${res.models.length} 个当前账号可用模型`;
    } else {
      aiStatusOk.value = false;
      aiStatusMsg.value = '❌ ' + (res.error || '未拉取到可用模型');
    }
  } catch (e) {
    aiStatusOk.value = false;
    aiStatusMsg.value = '❌ ' + (e instanceof Error ? e.message : String(e));
  } finally {
    aiBusy.value = false;
  }
}

async function saveAi() {
  aiBusy.value = true;
  aiStatusMsg.value = '';
  try {
    const res = await api.saveAiConfig({ ...aiCfg });
    emit('updated-ai-config', res.ai_config);
    aiStatusOk.value = true;
    aiStatusMsg.value = '✅ AI 配置已保存到 D1 云库';
  } catch (e) {
    aiStatusOk.value = false;
    aiStatusMsg.value = '保存失败：' + (e instanceof Error ? e.message : String(e));
  } finally {
    aiBusy.value = false;
  }
}

async function testAi() {
  aiBusy.value = true;
  aiStatusMsg.value = '';
  try {
    const res = await api.testAiConfig({ ...aiCfg });
    aiStatusOk.value = res.ok;
    aiStatusMsg.value = res.ok ? res.text || '✅ AI 连通成功！' : '❌ ' + (res.error || '测试失败');
  } catch (e) {
    aiStatusOk.value = false;
    aiStatusMsg.value = '❌ ' + (e instanceof Error ? e.message : String(e));
  } finally {
    aiBusy.value = false;
  }
}

const busy = ref(false);
const statusMsg = ref('');
const statusOk = ref(true);
const importText = ref('');
const importMsg = ref('');

async function saveConfig() {
  busy.value = true;
  statusMsg.value = '';
  try {
    const res = await api.saveAlertConfig({ ...cfg });
    emit('updated-config', res.alert_config);
    statusOk.value = true;
    statusMsg.value = '✅ 配置已保存到 D1 云数据库';
  } catch (e) {
    statusOk.value = false;
    statusMsg.value = '保存失败：' + (e instanceof Error ? e.message : String(e));
  } finally {
    busy.value = false;
  }
}

async function sendTest() {
  busy.value = true;
  statusMsg.value = '';
  try {
    const res = await api.testAlertPush({ ...cfg });
    statusOk.value = res.ok;
    statusMsg.value = res.ok ? '✅ 测试推送已发送，请查看手机通知！' : '❌ 推送失败：' + (res.error || '未知错误');
    emit('refresh-logs');
  } catch (e) {
    statusOk.value = false;
    statusMsg.value = '请求异常：' + (e instanceof Error ? e.message : String(e));
  } finally {
    busy.value = false;
  }
}

async function runNow() {
  busy.value = true;
  statusMsg.value = '';
  try {
    const res = await api.runAlertNow();
    statusOk.value = true;
    statusMsg.value = `✅ 巡检完成：扫描 ${res.checked} 只标的，触发 ${res.alerts} 条预警`;
    emit('refresh-logs');
  } catch (e) {
    statusOk.value = false;
    statusMsg.value = '巡检失败：' + (e instanceof Error ? e.message : String(e));
  } finally {
    busy.value = false;
  }
}

async function doImport() {
  busy.value = true;
  importMsg.value = '';
  try {
    const parsed = JSON.parse(importText.value.trim());
    const res = await api.importLegacyJson(parsed);
    importMsg.value = `✅ 成功导入：持仓 ${res.imported.holdings}、观察 ${res.imported.watchlist}、复盘 ${res.imported.trades}`;
    importText.value = '';
    emit('reloaded');
  } catch (e) {
    importMsg.value = '❌ 导入失败：' + (e instanceof Error ? e.message : String(e));
  } finally {
    busy.value = false;
  }
}

async function downloadBackup() {
  const data = await api.exportBackupJson();
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `chan_pro_backup_${todayStr()}.json`;
  a.click();
}

async function toggleFullscreen() {
  try {
    if (!document.fullscreenElement && document.documentElement.requestFullscreen) {
      await document.documentElement.requestFullscreen();
    } else if (document.fullscreenElement && document.exitFullscreen) {
      await document.exitFullscreen();
    }
  } catch {}
}

function lockLogout() {
  api.logout();
}
</script>
