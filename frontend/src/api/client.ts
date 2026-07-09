// Thin typed client over the backend's REST envelope:
//   { success: boolean, data: T | null, error: string | null }
// Command validation errors arrive as FastAPI 422s with a `detail` field.

import type {
  CellStateDto,
  CommandType,
  EventDto,
  LadderRungDto,
  MetaDto,
} from "../types";

interface Envelope<T> {
  success: boolean;
  data: T | null;
  error: string | null;
}

export class ApiError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiError";
  }
}

function detailToMessage(detail: unknown): string | null {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) =>
        item && typeof item === "object" && "msg" in item
          ? String((item as { msg: unknown }).msg)
          : null,
      )
      .filter((part): part is string => part !== null);
    if (parts.length > 0) return parts.join("; ");
  }
  return null;
}

async function errorFromResponse(path: string, response: Response): Promise<ApiError> {
  let message = `${path} failed (HTTP ${response.status})`;
  try {
    const body = (await response.json()) as { detail?: unknown; error?: unknown };
    const detail = detailToMessage(body.detail) ?? detailToMessage(body.error);
    if (detail !== null) message = detail;
  } catch {
    // Non-JSON error body; keep the status-based message.
  }
  return new ApiError(message);
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new ApiError(`Cannot reach the simulator at ${path} — is the backend running?`);
  }
  if (!response.ok) throw await errorFromResponse(path, response);

  let body: Envelope<T>;
  try {
    body = (await response.json()) as Envelope<T>;
  } catch {
    throw new ApiError(`${path} returned a malformed response`);
  }
  if (!body.success || body.data == null) {
    throw new ApiError(body.error ?? `${path} reported failure`);
  }
  return body.data;
}

export function fetchState(): Promise<CellStateDto> {
  return requestJson<CellStateDto>("/api/state");
}

export function fetchMeta(): Promise<MetaDto> {
  return requestJson<MetaDto>("/api/meta");
}

export function fetchLadder(): Promise<LadderRungDto[]> {
  return requestJson<LadderRungDto[]>("/api/ladder");
}

export function fetchEvents(limit = 100): Promise<EventDto[]> {
  return requestJson<EventDto[]>(`/api/events?limit=${limit}`);
}

export async function sendCommand(
  type: CommandType,
  payload: Record<string, unknown> = {},
): Promise<void> {
  await requestJson<{ accepted: string }>("/api/command", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ type, payload }),
  });
}
