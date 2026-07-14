import type { SseEvent } from "@/lib/sse-types";
import { apiUrl } from "@/lib/api";

interface StreamOptions {
  baseDelayMs?: number;
  maxDelayMs?: number;
}

const SSE_EVENT_TYPES = [
  "node.created",
  "node.updated",
  "edge.created",
  "checkpoint.created",
  "side_effect.logged",
  "replay.created",
  "group.opened",
  "group.closed",
] as const;

export class RunEventStream {
  private source: EventSource | null = null;
  private retryAttempt = 0;
  private retryTimer: ReturnType<typeof setTimeout> | null = null;
  private closed = false;
  private readonly baseDelayMs: number;
  private readonly maxDelayMs: number;

  constructor(
    private readonly runId: string,
    private readonly onEvent: (event: SseEvent) => void,
    // SSE connects directly to the backend: the Next.js rewrite proxy applies
    // gzip to event streams, which buffers them indefinitely.
    private readonly baseUrl = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000",
    options: StreamOptions = {},
  ) {
    this.baseDelayMs = options.baseDelayMs ?? 1_000;
    this.maxDelayMs = options.maxDelayMs ?? 30_000;
    this.connect();
  }

  close() {
    this.closed = true;
    if (this.retryTimer) clearTimeout(this.retryTimer);
    this.source?.close();
    this.source = null;
  }

  private connect() {
    if (this.closed) return;
    const source = new EventSource(apiUrl(`/api/runs/${this.runId}/events`, this.baseUrl));
    this.source = source;
    const handleMessage = (message: MessageEvent) => {
      this.retryAttempt = 0;
      this.onEvent(JSON.parse(message.data) as SseEvent);
    };
    // The backend publishes named events (`event: node.created`), which do not
    // fire `onmessage`; keep `onmessage` for unnamed events as well.
    source.onmessage = handleMessage;
    for (const type of SSE_EVENT_TYPES) {
      source.addEventListener(type, handleMessage as EventListener);
    }
    source.onerror = () => {
      source.close();
      if (this.closed) return;
      const delay = Math.min(this.maxDelayMs, this.baseDelayMs * 2 ** this.retryAttempt);
      this.retryAttempt += 1;
      this.retryTimer = setTimeout(() => this.connect(), delay);
    };
  }
}
