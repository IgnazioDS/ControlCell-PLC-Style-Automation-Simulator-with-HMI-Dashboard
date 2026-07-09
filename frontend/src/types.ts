// Mirrors the backend's serialize.py contract.

export type Mode =
  | "STOPPED" | "STARTING" | "RUNNING" | "STOPPING"
  | "FAULTED" | "ESTOP" | "RESETTING";

export type Beacon = "RED" | "AMBER" | "GREEN";

export type AlarmSeverity = "INFO" | "WARNING" | "CRITICAL";

export type AlarmLifecycle = "ACTIVE_UNACKED" | "ACTIVE_ACKED" | "CLEARED_UNACKED";

export interface PartDto {
  id: number;
  position: number;
  processed: boolean;
  jammed: boolean;
}

export interface AlarmDto {
  id: number;
  code: string;
  message: string;
  severity: AlarmSeverity;
  state: AlarmLifecycle;
  raised_at: number;
  cleared_at: number | null;
}

export interface CellStateDto {
  sim_time: number;
  scan_count: number;
  scan_time_ms: number;
  mode: Mode;
  beacon: Beacon;
  horn: boolean;
  motor_run: boolean;
  clamp_closed: boolean;
  belt_speed: number;
  estop_pressed: boolean;
  guard_closed: boolean;
  injected_faults: string[];
  faults: string[];
  running_time: number;
  sensors: Record<string, boolean>;
  station: { phase: string; timer: number; part_id: number | null };
  parts: PartDto[];
  alarms: AlarmDto[];
  counters: {
    parts_in: number;
    parts_out: number;
    parts_good: number;
    parts_scrap: number;
  };
  tags: Record<string, boolean>;
}

export interface EventDto {
  seq?: number;
  type: string;
  sim_time: number;
  severity: AlarmSeverity;
  message: string;
  wall_time?: string;
  data?: Record<string, unknown>;
}

export interface LadderContactDto {
  tag: string;
  negated: boolean;
}

export interface LadderRungDto {
  number: number;
  comment: string;
  coil: string;
  branches: LadderContactDto[][];
}

export interface MetaDto {
  belt_length: number;
  sensors: Record<string, number>;
  sensor_window: number;
  speed_limits: { min: number; max: number };
  injectable_faults: string[];
}

export type CommandType =
  | "START" | "STOP" | "ESTOP_PRESS" | "ESTOP_RELEASE" | "RESET"
  | "GUARD_OPEN" | "GUARD_CLOSE" | "ACK_ALARM"
  | "INJECT_FAULT" | "CLEAR_FAULT" | "SET_SPEED";
