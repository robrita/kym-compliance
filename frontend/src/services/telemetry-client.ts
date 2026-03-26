export type ClientTelemetryEvent = {
  kind: string;
  message: string;
  stack?: string;
  url?: string;
  component?: string;
  metadata?: Record<string, unknown>;
  occurredAt?: string;
};

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

let globalCaptureInitialized = false;

function getCurrentUrl(): string {
  if (typeof window === "undefined") {
    return "unknown";
  }
  return window.location.href;
}

function normalizeEvent(event: ClientTelemetryEvent): ClientTelemetryEvent {
  return {
    ...event,
    occurredAt: event.occurredAt ?? new Date().toISOString(),
    url: event.url ?? getCurrentUrl(),
    metadata: event.metadata ?? {},
  };
}

function logLocally(event: ClientTelemetryEvent): void {
  console.error("client.telemetry", event);
}

async function sendToBackend(event: ClientTelemetryEvent): Promise<void> {
  try {
    await fetch(`${API_BASE}/telemetry/frontend-error`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(event),
      keepalive: true,
    });
  } catch {
    console.warn("Failed to deliver frontend telemetry event to backend");
  }
}

export function captureClientError(event: ClientTelemetryEvent): void {
  const normalized = normalizeEvent(event);
  logLocally(normalized);
  void sendToBackend(normalized);
}

export function setupGlobalErrorCapture(): void {
  if (globalCaptureInitialized) {
    return;
  }

  if (typeof window === "undefined") {
    return;
  }

  globalCaptureInitialized = true;

  window.addEventListener("error", (event) => {
    captureClientError({
      kind: "runtime",
      message: event.message || "Runtime error",
      stack: event.error instanceof Error ? event.error.stack : undefined,
      metadata: {
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
      },
    });
  });

  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;
    let message = "Unhandled promise rejection";
    let stack: string | undefined;

    if (reason instanceof Error) {
      message = reason.message;
      stack = reason.stack;
    } else if (typeof reason === "string") {
      message = reason;
    }

    captureClientError({
      kind: "unhandledrejection",
      message,
      stack,
    });
  });
}
