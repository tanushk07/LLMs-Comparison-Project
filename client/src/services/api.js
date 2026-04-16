/**
 * API Service — centralized HTTP client for the backend.
 * 
 * Same pattern as you'd use in any React + Express app:
 * Instead of scattering fetch() calls across components,
 * we put them all here for single-source-of-truth.
 */

const API_BASE = 'http://localhost:8000/api';

/** Generic fetch wrapper with error handling */
async function api(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  
  const config = {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  };

  const response = await fetch(url, config);
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `API error: ${response.status}`);
  }
  
  return response.json();
}

// ── Prompt APIs ──────────────────────────────────────────────────

/** Submit a prompt to multiple LLMs */
export async function submitPrompt(text, models, config = {}) {
  return api('/prompts/', {
    method: 'POST',
    body: JSON.stringify({
      text,
      models,
      config: { temperature: 0.7, max_tokens: 512, ...config },
    }),
  });
}

/** List all prompts (paginated) */
export async function listPrompts(skip = 0, limit = 20) {
  return api(`/prompts/?skip=${skip}&limit=${limit}`);
}

/** Get a single prompt with its responses */
export async function getPrompt(promptId) {
  return api(`/prompts/${promptId}`);
}

/** Get available LLM models */
export async function getAvailableModels() {
  return api('/prompts/models/available');
}

// ── Evaluation APIs ──────────────────────────────────────────────

/** Submit a human evaluation */
export async function submitEvaluation(evalData) {
  return api('/evaluations/', {
    method: 'POST',
    body: JSON.stringify(evalData),
  });
}

/** List evaluations with optional filters */
export async function listEvaluations(filters = {}) {
  const params = new URLSearchParams(filters).toString();
  return api(`/evaluations/?${params}`);
}

/** Export preference pairs (for RLHF) */
export async function exportPreferencePairs() {
  return api('/evaluations/export/preferences');
}

// ── Metrics APIs ─────────────────────────────────────────────────

/** Get global dashboard metrics */
export async function getMetrics() {
  return api('/metrics/');
}

/** Get metrics for a specific prompt */
export async function getPromptMetrics(promptId) {
  return api(`/metrics/${promptId}`);
}
