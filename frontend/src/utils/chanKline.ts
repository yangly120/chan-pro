import {
  init,
  dispose,
  registerOverlay,
  LineType,
  PolygonType,
  TooltipShowRule,
  type Chart,
  type KLineData,
  type DeepPartial,
  type Styles,
} from 'klinecharts';

let overlaysRegistered = false;

export function ensureChanOverlaysRegistered() {
  if (overlaysRegistered) return;
  overlaysRegistered = true;

  // 1. Chan Zhongshu (semi-transparent dashed blue rectangle)
  registerOverlay({
    name: 'chanZhongshu',
    totalStep: 3,
    lock: true,
    needDefaultPointFigure: false,
    needDefaultXAxisFigure: false,
    needDefaultYAxisFigure: false,
    createPointFigures: ({ coordinates, overlay }) => {
      if (coordinates.length < 2) return [];
      const [p1, p2] = coordinates;
      const x = Math.min(p1.x, p2.x);
      const y = Math.min(p1.y, p2.y);
      const width = Math.max(2, Math.abs(p2.x - p1.x));
      const height = Math.max(2, Math.abs(p2.y - p1.y));
      const isDark = Boolean(overlay.extendData?.dark);
      return [
        {
          type: 'rect',
          attrs: { x, y, width, height },
          styles: {
            style: PolygonType.StrokeFill,
            color: isDark ? 'rgba(59,130,246,0.18)' : 'rgba(37,99,235,0.11)',
            borderColor: isDark ? '#60a5fa' : '#2563eb',
            borderSize: 1.5,
            borderStyle: LineType.Dashed,
            borderDashedValue: [4, 3],
          },
          ignoreEvent: true,
        },
      ];
    },
  });

  // 2. Chan Bi (orange dashed polyline + fractal vertex dots)
  registerOverlay({
    name: 'chanBi',
    totalStep: 2,
    lock: true,
    needDefaultPointFigure: false,
    needDefaultXAxisFigure: false,
    needDefaultYAxisFigure: false,
    createPointFigures: ({ coordinates }) => {
      if (coordinates.length < 2) return [];
      const figs: any[] = [
        {
          type: 'line',
          attrs: { coordinates },
          styles: {
            style: LineType.Dashed,
            color: '#ea580c',
            size: 2,
            dashedValue: [5, 4],
          },
          ignoreEvent: true,
        },
      ];
      for (const c of coordinates) {
        figs.push({
          type: 'circle',
          attrs: { x: c.x, y: c.y, r: 3 },
          styles: {
            style: PolygonType.Fill,
            color: '#ea580c',
          },
          ignoreEvent: true,
        });
      }
      return figs;
    },
  });

  // 3. Horizontal Price Line (Stop Loss / Cost Price) with crisp pill label
  registerOverlay({
    name: 'chanPriceLine',
    totalStep: 2,
    lock: true,
    needDefaultPointFigure: false,
    needDefaultXAxisFigure: false,
    needDefaultYAxisFigure: false,
    createPointFigures: ({ coordinates, bounding, overlay }) => {
      if (!coordinates.length) return [];
      const y = coordinates[0].y;
      const ext = overlay.extendData || {};
      const color = ext.color || '#d97706';
      const label = ext.label || '';
      const dashed = ext.dashed !== false;
      const figs: any[] = [
        {
          type: 'line',
          attrs: {
            coordinates: [
              { x: 0, y },
              { x: bounding.width, y },
            ],
          },
          styles: {
            style: dashed ? LineType.Dashed : LineType.Solid,
            color,
            size: 1.4,
            dashedValue: ext.dotted ? [2, 3] : [5, 4],
          },
          ignoreEvent: true,
        },
      ];
      if (label) {
        figs.push({
          type: 'text',
          attrs: {
            x: bounding.width - 6,
            y: y - 4,
            text: label,
            align: 'right',
            baseline: 'bottom',
          },
          styles: {
            style: PolygonType.Fill,
            color: '#ffffff',
            backgroundColor: color,
            size: 10,
            weight: 700,
            borderRadius: 3,
            paddingLeft: 5,
            paddingRight: 5,
            paddingTop: 2,
            paddingBottom: 2,
          },
          ignoreEvent: true,
        });
      }
      return figs;
    },
  });

  // 4. Trade B/S Marker Pin
  registerOverlay({
    name: 'chanTradePin',
    totalStep: 2,
    lock: true,
    needDefaultPointFigure: false,
    needDefaultXAxisFigure: false,
    needDefaultYAxisFigure: false,
    createPointFigures: ({ coordinates, overlay }) => {
      if (!coordinates.length) return [];
      const { x, y } = coordinates[0];
      const ext = overlay.extendData || {};
      const isBuy = ext.side === 'B';
      const bg = isBuy ? '#dc2626' : '#059669';
      const text = ext.text || (isBuy ? 'B' : 'S');
      const dy = isBuy ? 14 : -14;
      return [
        {
          type: 'circle',
          attrs: { x, y, r: 3.5 },
          styles: { style: PolygonType.Fill, color: bg },
          ignoreEvent: true,
        },
        {
          type: 'text',
          attrs: {
            x,
            y: y + dy,
            text,
            align: 'center',
            baseline: isBuy ? 'top' : 'bottom',
          },
          styles: {
            style: PolygonType.Fill,
            color: '#ffffff',
            backgroundColor: bg,
            size: 10,
            weight: 700,
            borderRadius: 4,
            paddingLeft: 5,
            paddingRight: 5,
            paddingTop: 2,
            paddingBottom: 2,
          },
          ignoreEvent: true,
        },
      ];
    },
  });

  // 5. Trade Connecting Line (B -> S)
  registerOverlay({
    name: 'chanTradeLink',
    totalStep: 3,
    lock: true,
    needDefaultPointFigure: false,
    needDefaultXAxisFigure: false,
    needDefaultYAxisFigure: false,
    createPointFigures: ({ coordinates, overlay }) => {
      if (coordinates.length < 2) return [];
      const ext = overlay.extendData || {};
      return [
        {
          type: 'line',
          attrs: { coordinates: [coordinates[0], coordinates[1]] },
          styles: {
            style: ext.dashed ? LineType.Dashed : LineType.Solid,
            color: ext.color || '#dc2626',
            size: 2,
            dashedValue: [4, 3],
          },
          ignoreEvent: true,
        },
      ];
    },
  });
}

/**
 * Parse backend date string ("2026-12-31", "2026-12-31 15:00", "202612311500", "12-31 15:00")
 * into epoch ms cleanly without timezone shift.
 */
export function parseBarTimestamp(raw: string, fallbackIdx: number): number {
  const s = String(raw || '').trim();
  // YYYY-MM-DD HH:mm(:ss)?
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
  // YYYYMMDDHHmm (Tencent m30/m15 format)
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
  // Fallback sequential daily timestamps
  return Date.now() - (1000 - fallbackIdx) * 86400_000;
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
        showRule: isMobile ? TooltipShowRule.FollowCross : TooltipShowRule.Always,
        text: {
          size: isMobile ? 10 : 11,
          color: isDark ? '#cbd5e1' : '#334155',
          marginLeft: 6,
          marginTop: 4,
          marginRight: 6,
          marginBottom: 2,
        },
      },
    },
    indicator: {
      ohlc: { upColor: upCol, downColor: dnCol, noChangeColor: '#94a3b8' },
      bars: [
        { style: PolygonType.Fill, borderStyle: LineType.Solid, upColor: upCol, downColor: dnCol, noChangeColor: '#94a3b8' },
      ],
      lines: [
        { style: LineType.Solid, smooth: false, size: 1.2, color: '#fb923c' },
        { style: LineType.Solid, smooth: false, size: 1.3, color: '#0284c7' },
        { style: LineType.Solid, smooth: false, size: 1.2, color: '#a855f7' },
        { style: LineType.Solid, smooth: false, size: 1.2, color: '#34d399' },
      ],
      tooltip: {
        showRule: TooltipShowRule.Always,
        text: {
          size: isMobile ? 10 : 11,
          color: isDark ? '#cbd5e1' : '#475569',
          marginLeft: 6,
          marginTop: 3,
          marginRight: 6,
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
  ensureChanOverlaysRegistered();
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
  chart.setOffsetRightDistance(isMobile ? 20 : 48);

  // Main pane: BOLL(20, 2)
  chart.createIndicator(
    {
      name: 'BOLL',
      calcParams: [20, 2],
      styles: {
        lines: [
          { color: '#fb923c', size: 1.1 },
          { color: '#0284c7', size: 1.2 },
          { color: '#34d399', size: 1.1 },
        ],
      },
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
          { color: '#f59e0b', size: 1.2 },
          { color: '#3b82f6', size: 1.2 },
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
          { color: '#f59e0b', size: 1.1 },
          { color: '#3b82f6', size: 1.1 },
          { color: '#a855f7', size: 1.5 },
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

  const dateToTs = new Map<string, number>();
  const klineList: KLineData[] = [];
  for (let i = 0; i < ohlc.length; i++) {
    const row = ohlc[i];
    if (!Array.isArray(row) || row.length < 4) continue;
    // Backend ohlc format: [open, close, low, high] (ECharts convention)
    const [open, close, low, high] = row;
    const rawDate = fullDates[i] || dates[i] || '';
    const ts = parseBarTimestamp(rawDate, i);
    if (dates[i]) dateToTs.set(dates[i], ts);
    if (fullDates[i]) dateToTs.set(fullDates[i], ts);
    klineList.push({ timestamp: ts, open, high, low, close });
  }

  chart.applyNewData(klineList);
  if (opts.barSpace) {
    chart.setBarSpace(opts.barSpace);
  }
  chart.removeOverlay();

  // 1. Zhongshu Boxes
  const boxes = Array.isArray(ch.zs_boxes) && ch.zs_boxes.length ? ch.zs_boxes : ch.zs_box ? [ch.zs_box] : [];
  for (const box of boxes) {
    if (!box?.zg || !box?.zd || !box?.start_date || !box?.end_date) continue;
    const ts1 = dateToTs.get(box.start_date);
    const ts2 = dateToTs.get(box.end_date);
    if (ts1 === undefined || ts2 === undefined) continue;
    chart.createOverlay(
      {
        name: 'chanZhongshu',
        lock: true,
        points: [
          { timestamp: ts1, value: Number(box.zd) },
          { timestamp: ts2, value: Number(box.zg) },
        ],
        extendData: { dark: opts.isDark },
      },
      'candle_pane'
    );
  }

  // 2. Chan Bi (orange dashed stroke segments)
  const strokePts = Array.isArray(ch.stroke_points) ? ch.stroke_points : [];
  const biPoints: Array<{ timestamp: number; value: number }> = [];
  for (const sp of strokePts) {
    if (!Array.isArray(sp) || sp.length < 2) continue;
    const ts = dateToTs.get(String(sp[0]));
    const val = Number(sp[1]);
    if (ts !== undefined && Number.isFinite(val)) {
      biPoints.push({ timestamp: ts, value: val });
    }
  }
  if (biPoints.length >= 2) {
    chart.createOverlay(
      {
        name: 'chanBi',
        lock: true,
        points: biPoints,
      },
      'candle_pane'
    );
  }

  // 3. Stop Loss & Cost Price Horizontal Lines
  const lastTs = klineList.length ? klineList[klineList.length - 1].timestamp : undefined;
  if (lastTs !== undefined) {
    if (opts.stopLossPx && opts.stopLossPx > 0 && !opts.isIndex) {
      chart.createOverlay(
        {
          name: 'chanPriceLine',
          lock: true,
          points: [{ timestamp: lastTs, value: opts.stopLossPx }],
          extendData: { color: '#d97706', label: `止损 ${opts.stopLossPx}`, dashed: true },
        },
        'candle_pane'
      );
    }
    if (opts.costPrice && opts.costPrice > 0) {
      chart.createOverlay(
        {
          name: 'chanPriceLine',
          lock: true,
          points: [{ timestamp: lastTs, value: opts.costPrice }],
          extendData: { color: '#7c3aed', label: `成本 ${opts.costPrice}`, dashed: true, dotted: true },
        },
        'candle_pane'
      );
    }
  }

  // 4. Trade B/S Markers & Connecting Lines
  for (const tr of opts.trades || []) {
    const bBar = tr.buyIdx >= 0 && tr.buyIdx < klineList.length ? klineList[tr.buyIdx] : null;
    const sBar = tr.sellIdx >= 0 && tr.sellIdx < klineList.length ? klineList[tr.sellIdx] : null;
    if (bBar && tr.buyPrice > 0) {
      chart.createOverlay(
        {
          name: 'chanTradePin',
          lock: true,
          points: [{ timestamp: bBar.timestamp, value: tr.buyPrice }],
          extendData: { side: 'B', text: 'B' },
        },
        'candle_pane'
      );
    }
    if (sBar && tr.sellPrice > 0 && !tr.isOpen) {
      chart.createOverlay(
        {
          name: 'chanTradePin',
          lock: true,
          points: [{ timestamp: sBar.timestamp, value: tr.sellPrice }],
          extendData: { side: 'S', text: 'S' },
        },
        'candle_pane'
      );
    }
    if (bBar && sBar && tr.buyPrice > 0 && tr.sellPrice > 0) {
      chart.createOverlay(
        {
          name: 'chanTradeLink',
          lock: true,
          points: [
            { timestamp: bBar.timestamp, value: tr.buyPrice },
            { timestamp: sBar.timestamp, value: tr.sellPrice },
          ],
          extendData: {
            color: tr.pnlPct >= 0 ? '#dc2626' : '#059669',
            dashed: Boolean(tr.isOpen),
          },
        },
        'candle_pane'
      );
    }
  }
}

export { dispose as disposeKLineChart, type Chart as KLineChartInstance };
