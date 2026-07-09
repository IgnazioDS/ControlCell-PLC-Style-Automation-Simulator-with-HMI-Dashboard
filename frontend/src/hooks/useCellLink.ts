// Live link to the simulator: REST bootstrap for the first paint, then a
// WebSocket for 10 Hz state snapshots and immediate event batches. Reconnects
// with capped exponential backoff; a periodic ping keeps proxies from idling
// the socket out (the server consumes and ignores incoming text).

import { useEffect, useRef, useState } from "react";

import { fetchEvents, fetchState } from "../api/client";
import { mergeEvents } from "../lib/events";
import type { CellStateDto, EventDto } from "../types";

const RECONNECT_BASE_MS = 500;
const RECONNECT_MAX_MS = 8000;
const PING_INTERVAL_MS = 15000;
const BOOTSTRAP_EVENT_COUNT = 150;

type WsMessage =
  | { type: "state"; data: CellStateDto }
  | { type: "events"; data: EventDto[] };

export interface CellLink {
  state: CellStateDto | null;
  events: EventDto[];
  connected: boolean;
}

function wsUrl(): string {
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return `${scheme}://${window.location.host}/ws`;
}

function parseMessage(raw: string): WsMessage | null {
  try {
    const parsed = JSON.parse(raw) as { type?: unknown; data?: unknown };
    if (parsed.type === "state" && parsed.data !== null && typeof parsed.data === "object") {
      return { type: "state", data: parsed.data as CellStateDto };
    }
    if (parsed.type === "events" && Array.isArray(parsed.data)) {
      return { type: "events", data: parsed.data as EventDto[] };
    }
    return null;
  } catch {
    return null;
  }
}

export function useCellLink(): CellLink {
  const [state, setState] = useState<CellStateDto | null>(null);
  const [events, setEvents] = useState<EventDto[]>([]);
  const [connected, setConnected] = useState(false);
  const retriesRef = useRef(0);

  useEffect(() => {
    let disposed = false;
    let socket: WebSocket | null = null;
    let reconnectTimer: number | undefined;
    let pingTimer: number | undefined;

    async function bootstrap(): Promise<void> {
      try {
        const [initialState, initialEvents] = await Promise.all([
          fetchState(),
          fetchEvents(BOOTSTRAP_EVENT_COUNT),
        ]);
        if (disposed) return;
        setState((current) => current ?? initialState);
        setEvents((current) => mergeEvents(current, initialEvents));
      } catch {
        // Backend not up yet; the WebSocket reconnect loop keeps trying and
        // the first "state" frame fills the UI as soon as it arrives.
      }
    }

    function scheduleReconnect(): void {
      if (disposed) return;
      const delay = Math.min(
        RECONNECT_BASE_MS * 2 ** retriesRef.current,
        RECONNECT_MAX_MS,
      );
      retriesRef.current += 1;
      reconnectTimer = window.setTimeout(connect, delay);
    }

    function connect(): void {
      if (disposed) return;
      // Local binding so stale handlers from a previous connection can never
      // act on (or close) a newer socket after a reconnect.
      const ws = new WebSocket(wsUrl());
      socket = ws;

      ws.onopen = () => {
        // If teardown raced the open handshake, don't start a ping interval
        // the cleanup already ran past — it would leak past unmount.
        if (disposed) return;
        retriesRef.current = 0;
        setConnected(true);
        // Refresh the event backlog we may have missed while disconnected.
        void bootstrap();
        pingTimer = window.setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) ws.send("ping");
        }, PING_INTERVAL_MS);
      };

      ws.onmessage = (frame: MessageEvent<string>) => {
        const message = parseMessage(frame.data);
        if (message === null) return;
        if (message.type === "state") {
          setState(message.data);
        } else {
          setEvents((current) => mergeEvents(current, message.data));
        }
      };

      ws.onclose = () => {
        setConnected(false);
        if (pingTimer !== undefined) window.clearInterval(pingTimer);
        pingTimer = undefined;
        scheduleReconnect();
      };

      ws.onerror = () => {
        ws.close();
      };
    }

    void bootstrap();
    connect();

    return () => {
      disposed = true;
      if (reconnectTimer !== undefined) window.clearTimeout(reconnectTimer);
      if (pingTimer !== undefined) window.clearInterval(pingTimer);
      if (socket !== null) {
        socket.onclose = null; // don't schedule a reconnect from our own close
        socket.close();
      }
    };
  }, []);

  return { state, events, connected };
}
