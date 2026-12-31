import {
  init,
  dispose,
  registerIndicator,
  ActionType,
  DomPosition,
  LineType,
  PolygonType,
  TooltipShowRule,
  type Chart,
  type KLineData,
  type DeepPartial,
  type Styles,
} from 'klinecharts';

interface ChanIndicatorExtendData {
  isDark: boolean;
  boxes: Array<{ i1: number; i2: number; zd: number; zg: number }>;
  bi: Array<{ idx: number; val: number }>;
  lines: Array<{ val: number; color: string; label: string; dotted?: boolean }>;
  trades: TradeMarkerInput[];
}

let chanIndicatorRegistered = false;

function drawRoundRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

export function ensureChanIndicatorRegistered() {
  if (chanIndicatorRegistered) return;
  chanIndicatorRegistered = true;

  // Render Chan Zhongshu, Bi, Stop-Loss/Cost Lines, and Trade B/S Markers directly inside
  // a non-interactive Indicator draw pass so users can NEVER accidentally grab or drag them.
  registerIndicator({
    name: 'CHAN_STRUCT',
    shortName: '',
    zLevel: 10,
    figures: [],
    calc: (dataList) => dataList.map(() => ({})),
    createTooltipDataSource: () => ({ name: '', calcParamsText: '', icons: [], values: [] }),
    draw: ({ ctx, indicator, bounding, xAxis, yAxis }) => {
      const ext = indicator.extendData as ChanIndicatorExtendData | undefined;
      if (!ext) return false;

      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, bounding.width, bounding.height);
      ctx.clip();

      // 1. Zhongshu Boxes
      for (const b of ext.boxes || []) {
        const x1 = xAxis.convertToPixel(b.i1);
        const x2 = xAxis.convertToPixel(b.i2);
        const y1 = yAxis.convertToPixel(b.zg);
        const y2 = yAxis.convertToPixel(b.zd);
        const rx = Math.min(x1, x2);
        const ry = Math.min(y1, y2);
        const rw = Math.max(2, Math.abs(x2 - x1));
        const rh = Math.max(2, Math.abs(y2 - y1));
        if (rx + rw < 0 || rx > bounding.width) continue;

        ctx.fillStyle = ext.isDark ? 'rgba(59,130,246,0.18)' : 'rgba(37,99,235,0.11)';
        ctx.fillRect(rx, ry, rw, rh);
        ctx.strokeStyle = ext.isDark ? '#60a5fa' : '#2563eb';
        ctx.lineWidth = 1.5;
        ctx.setLineDash([4, 3]);
        ctx.strokeRect(rx, ry, rw, rh);
        ctx.setLineDash([]);
      }

      // 2. Chan Bi (orange dashed polyline + vertex dots)
      const bi = ext.bi || [];
      if (bi.length >= 2) {
        ctx.beginPath();
        ctx.strokeStyle = '#ea580c';
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 4]);
        for (let i = 0; i < bi.length; i++) {
          const px = xAxis.convertToPixel(bi[i].idx);
          const py = yAxis.convertToPixel(bi[i].val);
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.fillStyle = '#ea580c';
        for (const p of bi) {
          const px = xAxis.convertToPixel(p.idx);
          if (px < -10 || px > bounding.width + 10) continue;
          const py = yAxis.convertToPixel(p.val);
          ctx.beginPath();
          ctx.arc(px, py, 3, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // 3. Stop-Loss & Cost Price Horizontal Lines
      for (const ln of ext.lines || []) {
        const y = yAxis.convertToPixel(ln.val);
        if (y < -10 || y > bounding.height + 10) continue;
        ctx.beginPath();
        ctx.strokeStyle = ln.color;
        ctx.lineWidth = 1.4;
        ctx.setLineDash(ln.dotted ? [2, 3] : [5, 4]);
        ctx.moveTo(0, y);
        ctx.lineTo(bounding.width, y);
        ctx.stroke();
        ctx.setLineDash([]);

        if (ln.label) {
          ctx.font = '700 10px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
          const tw = ctx.measureText(ln.label).width;
          const pw = tw + 10;
          const ph = 16;
          const px = bounding.width - pw - 6;
          const py = Math.max(2, y - ph - 2);
          ctx.fillStyle = ln.color;
          drawRoundRect(ctx, px, py, pw, ph, 3);
          ctx.fill();
          ctx.fillStyle = '#ffffff';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(ln.label, px + pw / 2, py + ph / 2);
        }
      }

      // 4. Trade B/S Markers & Connecting Lines
      for (const tr of ext.trades || []) {
        const hasB = tr.buyIdx >= 0 && tr.buyPrice > 0;
        const hasS = tr.sellIdx >= 0 && tr.sellPrice > 0;
        const bx = hasB ? xAxis.convertToPixel(tr.buyIdx) : 0;
        const by = hasB ? yAxis.convertToPixel(tr.buyPrice) : 0;
        const sx = hasS ? xAxis.convertToPixel(tr.sellIdx) : 0;
        const sy = hasS ? yAxis.convertToPixel(tr.sellPrice) : 0;

        if (hasB && hasS) {
          ctx.beginPath();
          ctx.strokeStyle = tr.pnlPct >= 0 ? '#dc2626' : '#059669';
          ctx.lineWidth = 2;
          ctx.setLineDash(tr.isOpen ? [4, 3] : []);
          ctx.moveTo(bx, by);
          ctx.lineTo(sx, sy);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        if (hasB && bx >= -20 && bx <= bounding.width + 20) {
          ctx.fillStyle = '#dc2626';
          ctx.beginPath();
          ctx.arc(bx, by, 3.5, 0, Math.PI * 2);
          ctx.fill();
          drawRoundRect(ctx, bx - 9, by + 6, 18, 16, 4);
          ctx.fill();
          ctx.fillStyle = '#ffffff';
          ctx.font = '700 10px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('B', bx, by + 14);
        }

        if (hasS && !tr.isOpen && sx >= -20 && sx <= bounding.width + 20) {
          ctx.fillStyle = '#059669';
          ctx.beginPath();
          ctx.arc(sx, sy, 3.5, 0, Math.PI * 2);
          ctx.fill();
          drawRoundRect(ctx, sx - 9, sy - 22, 18, 16, 4);
          ctx.fill();
          ctx.fillStyle = '#ffffff';
          ctx.font = '700 10px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('S', sx, sy - 14);
        }
      }

      ctx.restore();
      return false;
    },
  });
}

/**
 * Parse backend date string ("2026-12-31", "2026-12-31 15:00", "202612311500")
 * into epoch ms cleanly without timezone shift.
 */
export function parseBarTimestamp(raw: string, fallbackIdx: number): number {
  const s = String(raw || '').trim();
  let m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{1,2}))?/);
  if (m) {
    return new Date(
      Number(m[1]),
      Number(m[2]) - 1,
      Number(m[3]),
      m[4] ? Number(m[4]) : 15,
      m[5] ? Number(m[5]) : 0,
      0
    ).getTime();
  }
  m = s.match(/^(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})$/);
  if (m) {
    return new Date(
      Number(m[1]),
      Number(m[2]) - 1,
      Number(m[3]),
      Number(m[4]),
      Number(m[5]),
      0
    ).getTime();
  }
  return Date.now() - (1000 - fallbackIdx) * 86400_000;
}

function solidLine(color: string, size = 1.2) {
  return { style: LineType.Solid, smooth: false, size, color, dashedValue: [2, 2] };
}

export function buildKLineStyles(isDark: boolean, isMobile: boolean): DeepPartial<Styles> {
  const upCol = isDark ? '#f87171' : '#dc2626';
  const dnCol = isDark ? '#34d399' : '#059669';
  const gridCol = isDark ? '#1e293b' : '#f1f5f9';
  const borderCol = isDark ? '#334155' : '#cbd5e1';
  const textCol = isDark ? '#94a3b8' : '#475569';
  const crossBg = isDark ? '#334155' : '#1e293b';

  return {
    grid: {
      show: true,
      horizontal: { show: true, size: 1, color: gridCol, style: LineType.Dashed, dashedValue: [3, 3] },
      vertical: { show: true, size: 1, color: gridCol, style: LineType.Dashed, dashedValue: [3, 3] },
    },
    candle: {
      bar: {
        upColor: upCol,
        downColor: dnCol,
        noChangeColor: '#94a3b8',
        upBorderColor: upCol,
        downBorderColor: dnCol,
        noChangeBorderColor: '#94a3b8',
        upWickColor: upCol,
        downWickColor: dnCol,
        noChangeWickColor: '#94a3b8',
      },
      priceMark: {
        show: true,
        high: { show: true, color: textCol, textSize: 10 },
        low: { show: true, color: textCol, textSize: 10 },
        last: {
          show: true,
          upColor: upCol,
          downColor: dnCol,
          noChangeColor: '#64748b',
          line: { show: true, style: LineType.Dashed, dashedValue: [3, 3], size: 1 },
          text: { show: true, size: 11, color: '#ffffff', paddingLeft: 4, paddingRight: 4, paddingTop: 2, paddingBottom: 2, borderRadius: 2 },
        },
      },
      tooltip: {
        showRule: TooltipShowRule.Always,
        custom: ({ current }) => {
          if (!current) return [];
          const d = new Date(current.timestamp);
          const mo = String(d.getMonth() + 1).padStart(2, '0');
          const da = String(d.getDate()).padStart(2, '0');
          const hh = String(d.getHours()).padStart(2, '0');
          const mm = String(d.getMinutes()).padStart(2, '0');
          const tStr = hh === '15' && mm === '00' ? `${mo}-${da}` : `${mo}-${da} ${hh}:${mm}`;
          const col = current.close >= current.open ? upCol : dnCol;
          return [
            { title: '', value: tStr },
            { title: '开:', value: { text: current.open.toFixed(2), color: col } },
            { title: '高:', value: { text: current.high.toFixed(2), color: col } },
            { title: '低:', value: { text: current.low.toFixed(2), color: col } },
            { title: '收:', value: { text: current.close.toFixed(2), color: col } },
          ];
        },
        text: {
          size: isMobile ? 9 : 11,
          color: isDark ? '#cbd5e1' : '#334155',
          marginLeft: isMobile ? 4 : 6,
          marginTop: isMobile ? 2 : 4,
          marginRight: isMobile ? 4 : 6,
          marginBottom: 2,
        },
      },
    },
    indicator: {
      ohlc: { upColor: upCol, downColor: dnCol, noChangeColor: '#94a3b8' },
      bars: [
        {
          style: PolygonType.Fill,
          borderStyle: LineType.Solid,
          borderSize: 1,
          borderDashedValue: [2, 2],
          upColor: upCol,
          downColor: dnCol,
          noChangeColor: '#94a3b8',
        },
      ],
      lines: [
        solidLine('#fb923c', 1.2),
        solidLine('#0284c7', 1.3),
        solidLine('#a855f7', 1.2),
        solidLine('#34d399', 1.2),
      ],
      tooltip: {
        showRule: TooltipShowRule.Always,
        showParams: !isMobile,
        text: {
          size: isMobile ? 9 : 11,
          color: isDark ? '#cbd5e1' : '#475569',
          marginLeft: isMobile ? 4 : 6,
          marginTop: isMobile ? 2 : 3,
          marginRight: isMobile ? 4 : 6,
          marginBottom: 2,
        },
      },
    },
    xAxis: {
      show: true,
      axisLine: { show: true, color: borderCol, size: 1 },
      tickText: { show: true, color: textCol, size: isMobile ? 10 : 11 },
      tickLine: { show: true, size: 1, length: 3, color: borderCol },
    },
    yAxis: {
      show: true,
      axisLine: { show: true, color: borderCol, size: 1 },
      tickText: { show: true, color: textCol, size: isMobile ? 10 : 11 },
      tickLine: { show: true, size: 1, length: 3, color: borderCol },
    },
    separator: {
      size: 1,
      color: borderCol,
      fill: true,
      activeBackgroundColor: 'rgba(59,130,246,0.18)',
    },
    crosshair: {
      show: true,
      horizontal: {
        show: true,
        line: { show: true, style: LineType.Dashed, dashedValue: [4, 3], size: 1, color: '#64748b' },
        text: { show: true, color: '#ffffff', size: 11, backgroundColor: crossBg },
      },
      vertical: {
        show: true,
        line: { show: true, style: LineType.Dashed, dashedValue: [4, 3], size: 1, color: '#64748b' },
        text: { show: true, color: '#ffffff', size: 11, backgroundColor: crossBg },
      },
    },
  };
}

export interface ChanChartPayload {
  dates: string[];
  full_dates?: string[];
  ohlc: number[][];
  zs_boxes?: any[];
  zs_box?: any;
  stroke_points?: Array<[string, number]>;
}

export interface TradeMarkerInput {
  buyIdx: number;
  sellIdx: number;
  buyPrice: number;
  sellPrice: number;
  pnlPct: number;
  isOpen?: boolean;
}

export function createChanKLineInstance(
  container: HTMLElement,
  isDark: boolean,
  isMobile: boolean,
  period: 'day' | 'm30' | 'm15'
): Chart | null {
  ensureChanIndicatorRegistered();
  const chart = init(container, {
    locale: 'zh-CN',
    timezone: 'Asia/Shanghai',
    styles: buildKLineStyles(isDark, isMobile),
    customApi: {
      formatDate: (_dateTimeFormat, timestamp, _format, type) => {
        const d = new Date(timestamp);
        const y = d.getFullYear();
        const mo = String(d.getMonth() + 1).padStart(2, '0');
        const da = String(d.getDate()).padStart(2, '0');
        const hh = String(d.getHours()).padStart(2, '0');
        const mm = String(d.getMinutes()).padStart(2, '0');
        if (period === 'day') {
          return type === 'crosshair' ? `${y}-${mo}-${da}` : `${mo}-${da}`;
        }
        return type === 'crosshair' ? `${y}-${mo}-${da} ${hh}:${mm}` : `${mo}-${da} ${hh}:${mm}`;
      },
    },
  });
  if (!chart) return null;

  chart.setPriceVolumePrecision(2, 0);
  const rightGap = isMobile ? 10 : 18;
  const maxRight = isMobile ? 12 : 20;
  chart.setOffsetRightDistance(rightGap);
  chart.setMaxOffsetLeftDistance(isMobile ? 12 : 20);
  chart.setMaxOffsetRightDistance(maxRight);

  // Keep the latest bar pinned to the right edge when zooming out, and never zoom narrower than full width
  let clampingZoom = false;
  chart.subscribeAction(ActionType.OnZoom, () => {
    if (clampingZoom) return;
    const list = chart.getDataList();
    if (!list.length) return;
    const size = chart.getSize('candle_pane', DomPosition.Main);
    if (!size || size.width <= 0) return;

    clampingZoom = true;
    try {
      const usableW = Math.max(100, size.width - rightGap);
      const minBarSpace = usableW / list.length;
      if (chart.getBarSpace() < minBarSpace) {
        chart.setBarSpace(minBarSpace);
      }
      const pt = chart.convertToPixel({ dataIndex: list.length - 1 }, { paneId: 'candle_pane' }) as { x?: number };
      if (typeof pt?.x === 'number' && pt.x < size.width - maxRight - 4) {
        chart.scrollToRealTime(0);
      }
    } finally {
      clampingZoom = false;
    }
  });

  // Main pane: BOLL(20, 2) + non-interactive CHAN_STRUCT layer
  chart.createIndicator(
    {
      name: 'BOLL',
      calcParams: [20, 2],
      styles: {
        lines: [
          solidLine('#fb923c', 1.1),
          solidLine('#0284c7', 1.2),
          solidLine('#34d399', 1.1),
        ],
      },
    },
    true,
    { id: 'candle_pane' }
  );

  chart.createIndicator(
    {
      name: 'CHAN_STRUCT',
      extendData: { isDark, boxes: [], bi: [], lines: [], trades: [] },
    },
    true,
    { id: 'candle_pane' }
  );

  // Sub-pane 1: MACD(12, 26, 9)
  const subH = isMobile ? 76 : 96;
  chart.createIndicator(
    {
      name: 'MACD',
      calcParams: [12, 26, 9],
      styles: {
        lines: [
          solidLine('#f59e0b', 1.2),
          solidLine('#3b82f6', 1.2),
        ],
      },
    },
    false,
    { id: 'pane_macd', height: subH, dragEnabled: true }
  );

  // Sub-pane 2: KDJ(9, 3, 3)
  chart.createIndicator(
    {
      name: 'KDJ',
      calcParams: [9, 3, 3],
      styles: {
        lines: [
          solidLine('#f59e0b', 1.1),
          solidLine('#3b82f6', 1.1),
          solidLine('#a855f7', 1.5),
        ],
      },
    },
    false,
    { id: 'pane_kdj', height: subH, dragEnabled: true }
  );

  return chart;
}

export function applyChanDataAndOverlays(
  chart: Chart,
  ch: ChanChartPayload,
  opts: {
    isDark: boolean;
    stopLossPx?: number;
    costPrice?: number;
    isIndex?: boolean;
    trades?: TradeMarkerInput[];
    barSpace?: number;
  }
) {
  const dates = ch.dates || [];
  const fullDates = ch.full_dates || dates;
  const ohlc = ch.ohlc || [];

  const dateToIdx = new Map<string, number>();
  const klineList: KLineData[] = [];
  for (let i = 0; i < ohlc.length; i++) {
    const row = ohlc[i];
    if (!Array.isArray(row) || row.length < 4) continue;
    const [open, close, low, high] = row;
    const datePart = fullDates[i] || '';
    const shortPart = dates[i] || '';
    const timeMatch = shortPart.match(/(\d{1,2}:\d{2})/);
    const rawDate = datePart && timeMatch && !datePart.includes(':') ? `${datePart} ${timeMatch[1]}` : (datePart || shortPart);
    const ts = parseBarTimestamp(rawDate, i);
    const barIdx = klineList.length;
    if (dates[i]) dateToIdx.set(dates[i], barIdx);
    if (fullDates[i]) dateToIdx.set(fullDates[i], barIdx);
    klineList.push({ timestamp: ts, open, high, low, close });
  }

  // 1. Zhongshu Boxes (exact bar index)
  const rawBoxes = Array.isArray(ch.zs_boxes) && ch.zs_boxes.length ? ch.zs_boxes : ch.zs_box ? [ch.zs_box] : [];
  const boxes: ChanIndicatorExtendData['boxes'] = [];
  for (const box of rawBoxes) {
    if (!box?.zg || !box?.zd || !box?.start_date || !box?.end_date) continue;
    const i1 = dateToIdx.get(box.start_date);
    const i2 = dateToIdx.get(box.end_date);
    if (i1 !== undefined && i2 !== undefined) {
      boxes.push({ i1, i2, zd: Number(box.zd), zg: Number(box.zg) });
    }
  }

  // 2. Chan Bi (exact bar index)
  const bi: ChanIndicatorExtendData['bi'] = [];
  for (const sp of Array.isArray(ch.stroke_points) ? ch.stroke_points : []) {
    if (!Array.isArray(sp) || sp.length < 2) continue;
    const idx = dateToIdx.get(String(sp[0]));
    const val = Number(sp[1]);
    if (idx !== undefined && Number.isFinite(val)) {
      bi.push({ idx, val });
    }
  }

  // 3. Stop-Loss & Cost Price Horizontal Lines
  const lines: ChanIndicatorExtendData['lines'] = [];
  if (opts.stopLossPx && opts.stopLossPx > 0 && !opts.isIndex) {
    lines.push({ val: opts.stopLossPx, color: '#d97706', label: `止损 ${opts.stopLossPx}` });
  }
  if (opts.costPrice && opts.costPrice > 0) {
    lines.push({ val: opts.costPrice, color: '#7c3aed', label: `成本 ${opts.costPrice}`, dotted: true });
  }

  const extendData: ChanIndicatorExtendData = {
    isDark: opts.isDark,
    boxes,
    bi,
    lines,
    trades: opts.trades || [],
  };

  chart.overrideIndicator({ name: 'CHAN_STRUCT', extendData }, 'candle_pane');
  chart.applyNewData(klineList);
  if (opts.barSpace) {
    chart.setBarSpace(opts.barSpace);
  }
}

export { dispose as disposeKLineChart, type Chart as KLineChartInstance };
