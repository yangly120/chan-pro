// Zero-CORS Tencent JSONP Adapter for browser -> China Tencent live quotes & K-lines (~50ms)
let installed = false;

export function installTencentJsonpFetch(): void {
  if (installed) return;
  installed = true;

  const _origFetch = window.fetch.bind(window);
  const _OrigTD = window.TextDecoder;

  (window as unknown as Record<string, unknown>).TextDecoder = function (enc?: string, opts?: TextDecoderOptions) {
    const real = _OrigTD ? new _OrigTD(enc, opts) : null;
    return {
      decode(buf: unknown) {
        if (buf && typeof (buf as { __jsonpText?: string }).__jsonpText === 'string') {
          return (buf as { __jsonpText: string }).__jsonpText;
        }
        return real ? real.decode(buf as BufferSource) : String(buf || '');
      },
    };
  };

  let cbSeq = 0;
  function loadScript(src: string, charset?: string, signal?: AbortSignal | null): Promise<void> {
    return new Promise((resolve, reject) => {
      if (signal && signal.aborted) {
        reject(new Error('Aborted'));
        return;
      }
      const sc = document.createElement('script');
      sc.async = true;
      if (charset) sc.charset = charset;
      let done = false;
      const cleanup = () => {
        sc.onload = null;
        sc.onerror = null;
        if (sc.parentNode) sc.parentNode.removeChild(sc);
        if (signal) signal.removeEventListener('abort', onAbort);
      };
      const onAbort = () => {
        if (done) return;
        done = true;
        cleanup();
        reject(new Error('Aborted'));
      };
      if (signal) signal.addEventListener('abort', onAbort, { once: true });
      sc.onload = () => {
        if (done) return;
        done = true;
        cleanup();
        resolve();
      };
      sc.onerror = () => {
        if (done) return;
        done = true;
        cleanup();
        reject(new Error('Script load failed: ' + src));
      };
      sc.src = src;
      (document.head || document.documentElement).appendChild(sc);
    });
  }

  window.fetch = (async function (input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
    const signal = init?.signal;

    if (url === 'lib/stock_list.json' || url.endsWith('/lib/stock_list.json')) {
      return _origFetch('/stock_list.json', init);
    }
    if (url.includes('eastmoney.com')) {
      return { ok: false, status: 0, json: async () => ({}), text: async () => '{}' } as unknown as Response;
    }
    if (url.startsWith('https://qt.gtimg.cn/q=')) {
      const rawSyms = url.slice('https://qt.gtimg.cn/q='.length).split('&')[0];
      const syms = rawSyms.split(',').filter(Boolean);
      const bustUrl = `https://qt.gtimg.cn/r=${Date.now()}_${++cbSeq}&q=${rawSyms}`;
      await loadScript(bustUrl, 'gbk', signal);
      const lines: string[] = [];
      const win = window as unknown as Record<string, unknown>;
      for (const s of syms) {
        const v = win[`v_${s}`];
        if (v !== undefined) lines.push(`v_${s}="${v}";`);
      }
      const txt = lines.join('\n');
      return {
        ok: true,
        status: 200,
        arrayBuffer: async () => ({ __jsonpText: txt }),
        text: async () => txt,
      } as unknown as Response;
    }
    if (
      url.includes('ifzq.gtimg.cn/') ||
      url.includes('proxy.finance.qq.com/ifzqgtimg/') ||
      url.includes('web.ifzq.gtimg.cn/')
    ) {
      const cbVar = `__chan_k_${++cbSeq}`;
      const sep = url.includes('?') ? '&' : '?';
      const bustUrl = `${url}${sep}_var=${cbVar}&_r=${Date.now()}`;
      const win = window as unknown as Record<string, unknown>;
      try {
        await loadScript(bustUrl, 'utf-8', signal);
        const data = win[cbVar];
        try {
          delete win[cbVar];
        } catch {
          win[cbVar] = undefined;
        }
        if (!data || typeof data !== 'object') throw new Error('Empty JSONP payload');
        return {
          ok: true,
          status: 200,
          json: async () => data,
          text: async () => JSON.stringify(data),
        } as unknown as Response;
      } catch (e) {
        try {
          delete win[cbVar];
        } catch {
          win[cbVar] = undefined;
        }
        throw e;
      }
    }
    return _origFetch(input, init);
  }) as typeof window.fetch;
}
