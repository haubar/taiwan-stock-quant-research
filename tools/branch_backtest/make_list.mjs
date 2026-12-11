import { writeFileSync } from 'node:fs';
import { createRestDbFromEnv } from '/Users/clark/person/quant-overnight/src/db/rest.mjs';
const db = createRestDbFromEnv();
const days = (await db.select('trading_days', 'select=trade_date&order=trade_date.asc&limit=2000')).map((d) => d.trade_date);
const uniq = [...new Set(days)];
const PERIODS = { in: ['2024-07-09', '2025-12-31'], out: ['2026-01-01', '2026-12-10'] };
const TARGET = 40;
const pickDays = ([from, to]) => {
  const all = uniq.filter((d) => d >= from && d <= to);
  const step = Math.max(1, Math.floor(all.length / TARGET));
  return { all: all.length, step, picked: all.filter((_, i) => i % step === 0).slice(0, TARGET) };
};
const stockIds = new Map();
const list = [];
for (const [period, range] of Object.entries(PERIODS)) {
  const { all, step, picked } = pickDays(range);
  console.log(period, '交易日', all, '間隔', step, '取樣', picked.length);
  for (const d of picked) {
    const rows = await db.rpc('signal_rows', { p_from: d, p_to: d });
    const cands = rows.filter((r) => r.f_price && r.f_volume && r.next_open_x100 !== null && r.next_close_x100 !== null);
    const idx = uniq.indexOf(d);
    for (const r of cands) {
      if (!stockIds.has(r.stock_pk)) {
        const [s] = await db.select('stocks', `select=stock_id&stock_pk=eq.${r.stock_pk}`);
        stockIds.set(r.stock_pk, s?.stock_id);
      }
      list.push({ period, date: d, prevStart: uniq[idx - 4], prevEnd: uniq[idx - 1], stockId: stockIds.get(r.stock_pk), close: r.close_x100, nextOpen: r.next_open_x100, nextClose: r.next_close_x100, ret: r.ret });
    }
  }
}
writeFileSync('candidates.json', JSON.stringify(list));
const by = (p) => list.filter((x) => x.period === p).length;
console.log('候選股日 樣本內', by('in'), '樣本外', by('out'), '合計', list.length, '→ 預估請求', list.length * 2);
console.log('缺少 stockId', list.filter((x) => !x.stockId).length, '缺少前置日', list.filter((x) => !x.prevStart).length);
