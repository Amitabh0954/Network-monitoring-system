import { createContext, useCallback, useContext, useEffect, useMemo, useReducer } from "react";
import { createElement, ReactNode } from "react";
import { api } from "../api/client";
import { Device, Incident, Metric, WSMessage } from "../api/types";
import { useWebSocket } from "../hooks/useWebSocket";

const MAX_METRICS_PER_DEVICE = 200;

interface LiveState {
  loading: boolean;
  error: string | null;
  devices: Device[];
  incidents: Incident[];
  metricsByDevice: Record<string, Metric[]>;
}

interface LiveStateContextValue extends LiveState {
  ensureDeviceMetrics: (deviceId: string) => void;
}

type Action =
  | { type: "HYDRATE"; devices: Device[]; incidents: Incident[] }
  | { type: "HYDRATE_ERROR"; error: string }
  | { type: "METRIC"; metric: Metric }
  | { type: "SET_DEVICE_METRICS"; deviceId: string; metrics: Metric[] }
  | { type: "INCIDENT"; incident: Incident };

const initialState: LiveState = {
  loading: true,
  error: null,
  devices: [],
  incidents: [],
  metricsByDevice: {},
};

function reducer(state: LiveState, action: Action): LiveState {
  switch (action.type) {
    case "HYDRATE":
      return { ...state, loading: false, error: null, devices: action.devices, incidents: action.incidents };
    case "HYDRATE_ERROR":
      return { ...state, loading: false, error: action.error };
    case "METRIC": {
      const existing = state.metricsByDevice[action.metric.device_id] ?? [];
      const updated = [...existing, action.metric].slice(-MAX_METRICS_PER_DEVICE);
      return {
        ...state,
        metricsByDevice: { ...state.metricsByDevice, [action.metric.device_id]: updated },
      };
    }
    case "SET_DEVICE_METRICS": {
      if (state.metricsByDevice[action.deviceId]) return state; // already hydrated/live
      return {
        ...state,
        metricsByDevice: { ...state.metricsByDevice, [action.deviceId]: action.metrics },
      };
    }
    case "INCIDENT": {
      const others = state.incidents.filter((i) => i.id !== action.incident.id);
      return { ...state, incidents: [action.incident, ...others] };
    }
    default:
      return state;
  }
}

const LiveStateContext = createContext<LiveStateContextValue | null>(null);

export function LiveStateProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  useEffect(() => {
    Promise.all([api.getDevices(), api.getIncidents()])
      .then(([devices, incidents]) => {
        dispatch({ type: "HYDRATE", devices, incidents });
      })
      .catch(() => {
        dispatch({ type: "HYDRATE_ERROR", error: "Could not reach the backend API. Is it running?" });
      });
  }, []);

  useWebSocket((msg: WSMessage) => {
    if (msg.type === "metric") dispatch({ type: "METRIC", metric: msg.payload });
    if (msg.type === "incident") dispatch({ type: "INCIDENT", incident: msg.payload });
  });

  const ensureDeviceMetrics = useCallback((deviceId: string) => {
    api
      .getDeviceMetrics(deviceId)
      .then((metrics) => {
        dispatch({ type: "SET_DEVICE_METRICS", deviceId, metrics });
      })
      .catch(() => {
        // non-fatal: chart just stays empty for this device
      });
  }, []);

  const value = useMemo(() => ({ ...state, ensureDeviceMetrics }), [state, ensureDeviceMetrics]);
  return createElement(LiveStateContext.Provider, { value }, children);
}

export function useLiveState(): LiveStateContextValue {
  const ctx = useContext(LiveStateContext);
  if (!ctx) throw new Error("useLiveState must be used within LiveStateProvider");
  return ctx;
}
