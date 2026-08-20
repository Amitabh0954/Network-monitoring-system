export interface SeriesStats {
  current: number;
  avg: number;
  min: number;
  max: number;
  p95: number;
}

export function computeStats(values: number[]): SeriesStats | null {
  if (values.length === 0) return null;

  const sorted = [...values].sort((a, b) => a - b);
  const sum = values.reduce((a, b) => a + b, 0);
  const p95Index = Math.min(sorted.length - 1, Math.ceil(sorted.length * 0.95) - 1);

  return {
    current: values[values.length - 1],
    avg: sum / values.length,
    min: sorted[0],
    max: sorted[sorted.length - 1],
    p95: sorted[p95Index],
  };
}
