import { useEffect, useState } from "react";
export const base = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
export const names: Record<string, string> = {
  fp32: "ONNX FP32",
  int8: "ONNX INT8 · mixed",
  pytorch: "PyTorch FP32",
};
export type RecordRow = {
  verification_id: string;
  model: string;
  decision: string;
  similarity_score: number;
  threshold: number;
  inference_latency_ms: number;
  timestamp: string;
  experiment_id: string | null;
};
export async function request<T>(path: string, body?: FormData): Promise<T> {
  const r = await fetch(
    base + path,
    body ? { method: "POST", body } : undefined,
  );
  if (!r.ok)
    throw Error((await r.json().catch(() => null))?.detail || "Request failed");
  return r.json();
}
export function useData<T>(path: string) {
  const [state, set] = useState<{ data?: T; error?: string }>({});
  useEffect(() => {
    let current = true;
    set({});
    request<T>(path)
      .then((data) => {
        if (current) set({ data });
      })
      .catch((e) => {
        if (current) set({ error: e.message });
      });
    return () => {
      current = false;
    };
  }, [path]);
  return state;
}
