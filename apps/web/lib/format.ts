// Backend timestamps are UTC but serialized without a timezone suffix;
// `new Date()` would otherwise read them as local time.
export function parseUtcDate(value: string) {
  const hasZone = /(Z|[+-]\d{2}:?\d{2})$/.test(value);
  return new Date(hasZone ? value : `${value}Z`);
}

export function formatDateTime(value?: string | null) {
  if (!value) return "n/a";
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(parseUtcDate(value));
}

export function formatDuration(ms?: number | null) {
  if (ms == null) return "n/a";
  if (ms < 1_000) return `${ms}ms`;
  if (ms < 60_000) return `${(ms / 1_000).toFixed(1)}s`;
  return `${Math.round(ms / 60_000)}m`;
}

export function timeAgo(value?: string | null) {
  if (!value) return "never";
  const seconds = Math.max(0, Math.floor((Date.now() - parseUtcDate(value).getTime()) / 1_000));
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  return `${Math.floor(minutes / 60)}h ago`;
}
