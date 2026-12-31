import type { AiConfig, AlertConfig, AlertLog, Holding, TradeRecord, WatchItem } from '../types';

export type { AiConfig, AlertConfig, AlertLog, Holding, TradeRecord, WatchItem };

export interface BootstrapData {
  holdings: Holding[];
  watchlist: WatchItem[];
  trades: TradeRecord[];
  period: 'm30' | 'm15';
  alert_config: AlertConfig;
  ai_config: AiConfig;
  alert_logs: AlertLog[];
}

export interface AiAnalyzeResponse {
  ok: boolean;
  text: string;
  model: string;
  provider: string;
  sources?: Array<{ title: string; url: string }>;
  error?: string;
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    cache: 'no-store',
    credentials: 'same-origin',
    ...init,
    headers: {
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...(init?.headers || {}),
    },
  });
  if (res.status === 401) {
    location.reload();
    throw new Error('Unauthorized');
  }
  const j = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((j as { error?: string }).error || `HTTP ${res.status}`);
  return j as T;
}

export const api = {
  bootstrap: () => req<BootstrapData>('/api/bootstrap'),
  upsertHolding: (h: Partial<Holding>) => req<{ ok: boolean }>('/api/holdings', { method: 'PUT', body: JSON.stringify(h) }),
  deleteHolding: (code: string) => req<{ ok: boolean }>(`/api/holdings/${encodeURIComponent(code)}`, { method: 'DELETE' }),
  upsertWatch: (w: Partial<WatchItem>) => req<{ ok: boolean }>('/api/watchlist', { method: 'PUT', body: JSON.stringify(w) }),
  deleteWatch: (code: string) => req<{ ok: boolean }>(`/api/watchlist/${encodeURIComponent(code)}`, { method: 'DELETE' }),
  saveTrade: (t: Partial<TradeRecord>) => req<{ ok: boolean; id: string; pnl_amount: number; pnl_pct: number }>('/api/trades', { method: 'POST', body: JSON.stringify(t) }),
  deleteTrade: (id: string) => req<{ ok: boolean }>(`/api/trades/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  savePeriod: (period: 'm30' | 'm15') => req<{ ok: boolean; period: 'm30' | 'm15' }>('/api/settings/period', { method: 'PUT', body: JSON.stringify({ period }) }),
  saveAlertConfig: (cfg: AlertConfig) => req<{ ok: boolean; alert_config: AlertConfig }>('/api/settings/alerts', { method: 'PUT', body: JSON.stringify(cfg) }),
  testAlertPush: (cfg: AlertConfig) => req<{ ok: boolean; error?: string }>('/api/alerts/test', { method: 'POST', body: JSON.stringify(cfg) }),
  runAlertNow: () => req<{ ok: boolean; checked: number; alerts: number; skippedReason?: string; details: Array<{ code: string; name: string; signal: string; pushed: boolean; error?: string }> }>('/api/alerts/run', { method: 'POST' }),
  fetchAlertLogs: () => req<{ logs: AlertLog[] }>('/api/alerts/logs'),
  saveAiConfig: (cfg: AiConfig) => req<{ ok: boolean; ai_config: AiConfig }>('/api/settings/ai', { method: 'PUT', body: JSON.stringify(cfg) }),
  listAiModels: (cfg: AiConfig) => req<{ ok: boolean; models: Array<{ value: string; label: string }>; error?: string }>('/api/ai/models', { method: 'POST', body: JSON.stringify(cfg) }),
  testAiConfig: (cfg: AiConfig) => req<AiAnalyzeResponse>('/api/ai/test', { method: 'POST', body: JSON.stringify(cfg) }),
  analyzeWithAi: (mode: 'holdings' | 'stock' | 'journal', payload: Record<string, unknown>) =>
    req<AiAnalyzeResponse>('/api/ai/analyze', { method: 'POST', body: JSON.stringify({ mode, payload }) }),
  runAiJob: async (
    mode: 'holdings' | 'stock' | 'journal',
    payload: Record<string, unknown>,
    onProgress?: (msg: string) => void
  ): Promise<AiAnalyzeResponse> => {
    // 1. Start background job on Cloudflare Worker (<0.2s request, never times out on mobile)
    let jobId = '';
    let startErr: unknown = null;
    for (let i = 0; i < 2; i++) {
      try {
        const started = await req<{ ok: boolean; job_id: string }>('/api/ai/start', {
          method: 'POST',
          body: JSON.stringify({ mode, payload }),
        });
        jobId = started.job_id;
        break;
      } catch (e) {
        startErr = e;
        if (i === 0) await new Promise((ok) => setTimeout(ok, 500));
      }
    }
    if (!jobId) throw startErr instanceof Error ? startErr : new Error(String(startErr || '启动 AI 任务失败'));

    // 2. Short-poll every 1.5s (each GET is <0.15s; tolerates transient mobile 5G drops)
    const deadline = Date.now() + 90_000;
    let pollCount = 0;
    while (Date.now() < deadline) {
      await new Promise((ok) => setTimeout(ok, 1500));
      pollCount++;
      if (pollCount === 2) onProgress?.('AI 正在深度推理多级别缠论结构...');
      else if (pollCount === 6) onProgress?.('AI 正在整理精确止损与执行清单...');
      try {
        const st = await req<{ status: 'pending' | 'done' | 'error' } & Partial<AiAnalyzeResponse>>(`/api/ai/job/${encodeURIComponent(jobId)}`);
        if (st.status === 'done') {
          return {
            ok: true,
            text: st.text || '',
            model: st.model || '',
            provider: st.provider || '',
            sources: st.sources || [],
          };
        }
        if (st.status === 'error') {
          throw new Error(st.error || 'AI 分析失败');
        }
      } catch (e) {
        // Ignore transient network blips during polling; rethrow real API/model errors
        if (e instanceof Error && !/fetch|network|abort|load failed/i.test(e.message)) {
          throw e;
        }
      }
    }
    throw new Error('AI 分析超时，请点击重算');
  },
  streamAnalyzeWithAi: async (
    mode: 'holdings' | 'stock' | 'journal',
    payload: Record<string, unknown>,
    handlers: {
      onMeta?: (m: { model: string; provider: string }) => void;
      onThinking?: () => void;
      onDelta?: (chunk: string) => void;
      onSources?: (sources: Array<{ title: string; url: string }>) => void;
    }
  ) => {
    const runFallbackJson = async () => {
      let lastErr: unknown = null;
      for (let attempt = 0; attempt < 2; attempt++) {
        try {
          const r = await req<AiAnalyzeResponse>('/api/ai/analyze', {
            method: 'POST',
            body: JSON.stringify({ mode, payload }),
          });
          handlers.onMeta?.({ model: r.model || '', provider: r.provider || '' });
          if (r.text) handlers.onDelta?.(r.text);
          if (r.sources?.length) handlers.onSources?.(r.sources);
          return;
        } catch (e) {
          lastErr = e;
          if (attempt === 0) await new Promise((ok) => setTimeout(ok, 600));
        }
      }
      throw lastErr instanceof Error ? lastErr : new Error(String(lastErr));
    };

    let gotAnyDelta = false;
    try {
      const res = await fetch('/api/ai/stream', {
        method: 'POST',
        cache: 'no-store',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode, payload }),
      });
      if (res.status === 401) {
        location.reload();
        throw new Error('Unauthorized');
      }
      if (!res.ok || !res.body) {
        const j = await res.json().catch(() => ({}));
        throw new Error((j as { error?: string }).error || `HTTP ${res.status}`);
      }
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = '';
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const lines = buf.split('\n');
        buf = lines.pop() || '';
        for (const raw of lines) {
          const line = raw.trim();
          if (!line.startsWith('data:')) continue;
          const dataStr = line.slice(5).trim();
          if (!dataStr) continue;
          let ev: any = null;
          try { ev = JSON.parse(dataStr); } catch { continue; }
          if (ev.type === 'meta') handlers.onMeta?.({ model: ev.model || '', provider: ev.provider || '' });
          else if (ev.type === 'thinking') handlers.onThinking?.();
          else if (ev.type === 'delta' && ev.text) { gotAnyDelta = true; handlers.onDelta?.(String(ev.text)); }
          else if (ev.type === 'sources' && Array.isArray(ev.sources)) handlers.onSources?.(ev.sources);
          else if (ev.type === 'error') throw new Error(ev.error || 'AI 分析失败');
        }
      }
      if (!gotAnyDelta) await runFallbackJson();
    } catch (err) {
      if (!gotAnyDelta && err instanceof Error && /fetch|network|abort|stream/i.test(err.message)) {
        await runFallbackJson();
        return;
      }
      throw err;
    }
  },
  importLegacyJson: (payload: unknown) => req<{ ok: boolean; imported: { holdings: number; watchlist: number; trades: number } }>('/api/import', { method: 'POST', body: JSON.stringify(payload) }),
  startBackendScreen: (period: 'm30' | 'm15', strict_daily: boolean, sector_filter = 'chan_sectors') =>
    req<{ ok: boolean; job_id: string }>('/api/screen/start', {
      method: 'POST',
      body: JSON.stringify({ period, strict_daily, sector_filter }),
    }),
  pollBackendScreen: (jobId: string) =>
    req<{ status: 'running' | 'done' | 'error'; pct: number; msg: string; stocks: any[]; scanned: number; scope: string; updated_at?: string; error?: string }>(
      `/api/screen/status/${encodeURIComponent(jobId)}`
    ),
  fetchLatestScreen: (period: 'm30' | 'm15') =>
    req<{ status: string; stocks: any[]; scanned: number; scope: string; updated_at?: string }>(
      `/api/screen/latest?period=${period}`
    ),
  fetchMarketOverview: (period: 'm30' | 'm15') =>
    req<{ indices: any[]; thermo: { level: 'green' | 'yellow' | 'red'; text: string }; updated_at: string }>(
      `/api/market/overview?period=${period}`
    ),
  searchStocks: (q: string, limit = 10) =>
    req<{ items: any[] }>(`/api/stocks/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  analyzeBatch: (period: 'm30' | 'm15', items: Array<{ code: string; cost_price?: number; industry?: string; buy_date?: string }>) =>
    req<{ results: Record<string, any> }>('/api/analyze/batch', {
      method: 'POST',
      body: JSON.stringify({ period, items }),
    }),
  fetchKlineDetail: (code: string, period: 'm30' | 'm15' | 'day', costPrice = 0, isIndex = false, count = 0) =>
    req<{ ok: boolean; analysis: any; price: number; pct_chg: number; industry: string; daily_tag: string; sector_tag: string; tech_score: number | null; score_detail: string; error?: string }>(
      `/api/kline/${encodeURIComponent(code)}?period=${period}&cost_price=${costPrice}&is_index=${isIndex}${count > 0 ? `&count=${count}` : ''}`
    ),
  runStockBacktest: (code: string, period: 'm30' | 'm15' | 'day', mode: 'buy23' | 'high_win' | 'all' = 'buy23', isIndex = false) =>
    req<{
      ok: boolean;
      error?: string;
      range?: string;
      bars_tested?: number;
      summary?: {
        total: number;
        wins: number;
        losses: number;
        win_rate: number;
        strategy_return_pct: number;
        buy_hold_pct: number;
        avg_pnl_pct: number;
        avg_win_pct: number;
        avg_loss_pct: number;
        profit_loss_ratio: number;
        max_drawdown_pct: number;
        avg_hold_days: number;
      };
      trades?: Array<{
        buy_date: string;
        buy_full_date: string;
        sell_date: string;
        sell_full_date: string;
        buy_price: number;
        sell_price: number;
        pnl_pct: number;
        hold_days: number;
        buy_signal: string;
        sell_signal: string;
        high_win: boolean;
        is_open: boolean;
      }>;
    }>(`/api/backtest/${encodeURIComponent(code)}?period=${period}&mode=${mode}&is_index=${isIndex}`),
  exportBackupJson: () => req<Record<string, unknown>>('/api/export'),
  captureSnapshots: () => req<{ ok: boolean; saved: number }>('/api/snapshots/capture', { method: 'POST' }),
  fetchSnapshotTrack: () =>
    req<{ ok: boolean; items: any[]; summary: { all_80: { n: number; win_rate: number; avg_pnl: number }; top_85: { n: number; win_rate: number; avg_pnl: number } } }>('/api/snapshots/track'),
  logout: async () => {
    try {
      await fetch('/api/logout', { method: 'POST' });
    } catch {}
    location.reload();
  },
};
