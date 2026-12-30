export interface StockMeta {
  code: string;
  name: string;
  industry: string;
  market: string;
  py?: string;
}

export function getChanEngine(): Record<string, (...args: unknown[]) => unknown> {
  return (window as unknown as { ChanEngine: Record<string, (...args: unknown[]) => unknown> }).ChanEngine;
}

export function todayStr(): string {
  const d = new Date(Date.now() + 8 * 3600 * 1000);
  return d.toISOString().slice(0, 10);
}

export function isTradingHours(): boolean {
  const d = new Date(Date.now() + 8 * 3600 * 1000);
  const dow = d.getUTCDay();
  if (dow === 0 || dow === 6) return false;
  const hhmm = d.getUTCHours() * 100 + d.getUTCMinutes();
  return (hhmm >= 925 && hhmm <= 1135) || (hhmm >= 1255 && hhmm <= 1505);
}

// Inclusive trading days excluding weekends (e.g. Fri 12-25 -> Tue 12-29 = 3 days)
export function calcTradingDays(buyDate?: string, sellDate?: string): number | null {
  if (!buyDate || !sellDate) return null;
  const b = new Date(buyDate.slice(0, 10) + 'T00:00:00Z');
  const s = new Date(sellDate.slice(0, 10) + 'T00:00:00Z');
  if (Number.isNaN(b.getTime()) || Number.isNaN(s.getTime()) || s < b) return null;
  let days = 0;
  const cur = new Date(b);
  while (cur <= s) {
    const dow = cur.getUTCDay();
    if (dow !== 0 && dow !== 6) days++;
    cur.setUTCDate(cur.getUTCDate() + 1);
  }
  return Math.max(1, days);
}

export function fmtPct(v?: number | null): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '--';
  return (v >= 0 ? '+' : '') + v.toFixed(2) + '%';
}

export function fmtAmt(v?: number | null): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '--';
  return (v >= 0 ? '+' : '') + v.toFixed(0);
}

export function scoreBadgeClass(score?: number | null): string {
  if (!score) return 'bg-[#f1f5f9] text-[#64748b] border border-[#cbd5e1]';
  if (score >= 80) return 'bg-[#fef2f2] text-[#dc2626] border border-[#fecaca] font-bold';
  if (score >= 70) return 'bg-[#eff6ff] text-[#1d4ed8] border border-[#bfdbfe] font-bold';
  return 'bg-[#f1f5f9] text-[#64748b] border border-[#cbd5e1] font-semibold';
}

export function buyTagClass(buyType?: string): string {
  if (buyType === '三买') return 'bg-[#fef2f2] text-[#dc2626] border border-[#fecaca] font-bold';
  if (buyType === '二买') return 'bg-[#eff6ff] text-[#1d4ed8] border border-[#bfdbfe] font-bold';
  return 'bg-[#fffbeb] text-[#b45309] border border-[#fde68a] font-bold';
}

export function sectorTagClass(tag?: string): string {
  if (!tag) return '';
  if (tag.includes('顶背驰') || tag.includes('破位')) {
    return 'bg-[#fef2f2] text-[#dc2626] border border-[#fecaca] font-semibold';
  }
  return 'bg-[#eff6ff] text-[#1d4ed8] border border-[#bfdbfe] font-semibold';
}

export function sellBadgeClass(level?: string): string {
  if (level === 'danger') return 'bg-[#fef2f2] text-[#dc2626] border border-[#fecaca] font-bold';
  if (level === 'warn') return 'bg-[#fffbeb] text-[#b45309] border border-[#fde68a] font-bold';
  if (level === 'safe') return 'bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0] font-bold';
  return 'bg-[#f1f5f9] text-[#475569] border border-[#cbd5e1] font-semibold';
}

export function getBoardTag(code?: string): { label: string; cls: string } {
  const c = String(code || '').trim();
  if (c.startsWith('68')) return { label: '科', cls: 'bg-purple-100 text-purple-700 border border-purple-200' };
  if (c.startsWith('30')) return { label: '创', cls: 'bg-orange-100 text-orange-700 border border-orange-200' };
  if (c.startsWith('8') || c.startsWith('4') || c.startsWith('92')) return { label: '北', cls: 'bg-amber-100 text-amber-800 border border-amber-200' };
  if (c.startsWith('6')) return { label: '沪', cls: 'bg-slate-100 text-slate-600 border border-slate-200' };
  return { label: '深', cls: 'bg-slate-100 text-slate-600 border border-slate-200' };
}

export function matchBoardFilter(code: string, filter: string): boolean {
  const c = String(code || '').trim();
  if (filter === 'all') return true;
  if (filter === 'no_kc') return !c.startsWith('68');
  if (filter === 'kc') return c.startsWith('68');
  if (filter === 'cy') return c.startsWith('30');
  if (filter === 'zb') return c.startsWith('60') || c.startsWith('00');
  return true;
}

export function matchTradeBarIndex(fullDates: string[], targetDate?: string): number {
  if (!fullDates?.length || !targetDate) return -1;
  const ymd = targetDate.slice(0, 10);
  const compact = ymd.replace(/-/g, '');
  let idx = -1;
  for (let i = 0; i < fullDates.length; i++) {
    const d = String(fullDates[i] || '');
    if (d.startsWith(ymd) || d.startsWith(compact)) idx = i;
  }
  return idx;
}
