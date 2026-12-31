export interface Holding {
  code: string;
  name: string;
  industry: string;
  market: string;
  cost_price: number;
  shares: number;
  note?: string;
  created_at?: string;
  updated_at?: string;
}

export interface WatchItem {
  code: string;
  name: string;
  industry: string;
  market: string;
  note?: string;
  created_at?: string;
}

export interface TradeRecord {
  id: string;
  code: string;
  name: string;
  industry: string;
  market: string;
  buy_date: string;
  sell_date: string;
  buy_price: number;
  sell_price: number;
  shares: number;
  pnl_amount: number;
  pnl_pct: number;
  buy_signal: string;
  sell_signal: string;
  discipline?: string;
  note: string;
  created_at?: string;
}

export type AlertChannel = 'wxpusher' | 'pushplus' | 'serverchan' | 'feishu' | 'dingtalk' | 'bark' | 'webhook';

export interface AlertConfig {
  enabled: boolean;
  channel: AlertChannel;
  token: string;
  webhook_url: string;
  period: 'm30' | 'm15';
  alert_sell: boolean;
  alert_highwin: boolean;
  min_score: number;
  cooldown_min: number;
}

export interface AlertLog {
  id?: number;
  code: string;
  name: string;
  signal_type: string;
  signal_text: string;
  score: number | null;
  price: number | null;
  channel: string;
  pushed_ok: number;
  error_msg: string;
  created_at?: string;
}

export const DEFAULT_ALERT_CONFIG: AlertConfig = {
  enabled: false,
  channel: 'wxpusher',
  token: '',
  webhook_url: '',
  period: 'm30',
  alert_sell: true,
  alert_highwin: true,
  min_score: 80,
  cooldown_min: 60,
};

export type AiProvider = 'gemini' | 'deepseek' | 'openai';

export interface AiConfig {
  provider: AiProvider;
  api_key: string;
  model: string;
  base_url: string;
  enable_search: boolean;
}

export const DEFAULT_AI_CONFIG: AiConfig = {
  provider: 'deepseek',
  api_key: '',
  model: 'deepseek-flash',
  base_url: '',
  enable_search: true,
};
