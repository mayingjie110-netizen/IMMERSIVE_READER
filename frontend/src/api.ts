import type {
  ParseVocabResponse,
  PreviewResponse,
  TransformConfig,
  TransformResult,
  VocabEntry,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

async function handleResponse<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    let message = `请求失败 (${resp.status})`;
    try {
      const body = await resp.json();
      message = body.detail ?? message;
    } catch {
      // noop
    }
    throw new Error(message);
  }
  return (await resp.json()) as T;
}

export async function parseVocabFile(file: File): Promise<ParseVocabResponse> {
  const form = new FormData();
  form.append("file", file);
  const resp = await fetch(`${API_BASE}/api/vocab/parse`, {
    method: "POST",
    body: form,
  });
  return handleResponse<ParseVocabResponse>(resp);
}

export async function transformText(input: {
  text: string;
  vocabEntries: VocabEntry[];
  config: TransformConfig;
}): Promise<TransformResult> {
  const resp = await fetch(`${API_BASE}/api/text/transform`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  return handleResponse<TransformResult>(resp);
}

export async function previewText(input: {
  text: string;
  vocabEntries: VocabEntry[];
  config: TransformConfig;
  limit?: number;
}): Promise<PreviewResponse> {
  const resp = await fetch(`${API_BASE}/api/text/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...input, limit: input.limit ?? 20 }),
  });
  return handleResponse<PreviewResponse>(resp);
}
