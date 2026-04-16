import { useState, useEffect, useCallback } from 'react';
import StarRating from '../components/StarRating';
import { submitPrompt, getAvailableModels, submitEvaluation } from '../services/api';

const DIMENSION_KEYS = ['accuracy', 'clarity', 'helpfulness'];

function getModelBadgeClass(modelName) {
  if (!modelName) return '';
  const name = modelName.toLowerCase();
  if (name.includes('gpt'))    return 'gpt4';
  if (name.includes('claude')) return 'claude';
  if (name.includes('gemini')) return 'gemini';
  return '';
}

export default function PromptPage() {
  const [promptText, setPromptText] = useState('');
  const [selectedModels, setSelectedModels] = useState([]);
  const [availableModels, setAvailableModels] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modelsLoading, setModelsLoading] = useState(true);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);

  // Evaluation state
  const [scores, setScores] = useState({});
  const [dimensions, setDimensions] = useState({});
  const [rankings, setRankings] = useState({});
  const [feedback, setFeedback] = useState('');
  const [submittingEval, setSubmittingEval] = useState(false);

  // Load available models on mount
  useEffect(() => {
    let cancelled = false;
    setModelsLoading(true);

    getAvailableModels()
      .then((data) => {
        if (cancelled) return;
        const models = data.models || [];
        setAvailableModels(models);
        // Auto-select all available models
        setSelectedModels(models.map((m) => m.id));
      })
      .catch(() => {
        if (cancelled) return;
        // Fallback models if backend is unreachable
        const fallback = [
          { id: 'gpt-4o-mini', name: 'GPT-4o Mini' },
          { id: 'gemini-2.0-flash', name: 'Gemini 2.0 Flash' },
          { id: 'mock-claude', name: 'Mock Claude' },
        ];
        setAvailableModels(fallback);
        setSelectedModels(fallback.map((m) => m.id));
      })
      .finally(() => {
        if (!cancelled) setModelsLoading(false);
      });

    return () => { cancelled = true; };
  }, []);

  const showToast = useCallback((type, message) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 3500);
  }, []);

  function toggleModel(modelId) {
    setSelectedModels((prev) =>
      prev.includes(modelId)
        ? prev.filter((m) => m !== modelId)
        : [...prev, modelId]
    );
  }

  function resetEvalState() {
    setScores({});
    setDimensions({});
    setRankings({});
    setFeedback('');
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const trimmed = promptText.trim();
    if (!trimmed) {
      showToast('error', 'Please enter a prompt.');
      return;
    }
    if (selectedModels.length === 0) {
      showToast('error', 'Please select at least one model.');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);
    resetEvalState();

    try {
      const data = await submitPrompt(trimmed, selectedModels);
      // Validate response shape
      if (!data || !Array.isArray(data.responses)) {
        throw new Error('Invalid response from server.');
      }
      // Filter out error responses for display but keep them
      setResult(data);
    } catch (err) {
      setError(err.message || 'Something went wrong. Is the backend running?');
    } finally {
      setLoading(false);
    }
  }

  function updateScore(responseId, score) {
    setScores((prev) => ({ ...prev, [responseId]: score }));
  }

  function updateDimension(responseId, dim, value) {
    setDimensions((prev) => ({
      ...prev,
      [responseId]: { ...(prev[responseId] || {}), [dim]: value },
    }));
  }

  function updateRanking(responseId, rank) {
    if (rank === '') {
      setRankings((prev) => {
        const next = { ...prev };
        delete next[responseId];
        return next;
      });
      return;
    }
    const numRank = parseInt(rank, 10);
    if (isNaN(numRank) || numRank < 1) return;
    setRankings((prev) => ({ ...prev, [responseId]: numRank }));
  }

  async function handleSubmitEvaluation() {
    if (!result || !result.responses) return;

    const validResponses = result.responses.filter(
      (r) => r.response_text && !r.response_text.startsWith('[ERROR]')
    );
    const responseIds = validResponses.map((r) => r.id);
    const hasScores = responseIds.some((id) => scores[id]);
    const hasRankings = responseIds.some((id) => rankings[id]);

    if (!hasScores && !hasRankings) {
      showToast('error', 'Please rate or rank at least one response.');
      return;
    }

    // Validate rankings: check for duplicates
    const rankValues = Object.values(rankings);
    const uniqueRanks = new Set(rankValues);
    if (rankValues.length > 0 && uniqueRanks.size !== rankValues.length) {
      showToast('error', 'Each rank should be unique. Two responses cannot share the same rank.');
      return;
    }

    setSubmittingEval(true);

    const evalData = {
      prompt_id: result.prompt_id,
      evaluator_id: 'user_' + Date.now(),
      scores: responseIds
        .filter((id) => scores[id])
        .map((id) => ({
          response_id: id,
          score: scores[id],
          dimensions: dimensions[id] || null,
        })),
      rankings: responseIds
        .filter((id) => rankings[id])
        .map((id) => ({
          response_id: id,
          rank: rankings[id],
        })),
      feedback: feedback.trim() || null,
    };

    try {
      await submitEvaluation(evalData);
      showToast('success', 'Evaluation submitted successfully!');
    } catch (err) {
      showToast('error', err.message || 'Failed to submit evaluation.');
    } finally {
      setSubmittingEval(false);
    }
  }

  const modelList = availableModels;
  const hasValidResponses = result?.responses?.some(
    (r) => r.response_text && !r.response_text.startsWith('[ERROR]')
  );

  return (
    <div>
      <div className="page-header">
        <h1>Prompt Evaluation</h1>
        <p>Submit a prompt, compare LLM responses side-by-side, and rate their quality.</p>
      </div>

      {/* ── Prompt Input Form ──────────────────────────── */}
      <form onSubmit={handleSubmit} className="card" style={{ marginBottom: 20 }}>
        <div className="form-group">
          <label className="form-label" htmlFor="prompt-input">Your Prompt</label>
          <textarea
            id="prompt-input"
            className="textarea"
            placeholder="E.g., Explain quantum computing to a 5-year-old..."
            value={promptText}
            onChange={(e) => setPromptText(e.target.value)}
            disabled={loading}
            maxLength={10000}
          />
        </div>

        <div className="form-group">
          <label className="form-label">Select Models</label>
          {modelsLoading ? (
            <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>Loading models...</p>
          ) : (
            <div className="checkbox-group">
              {modelList.map((model) => (
                <label
                  key={model.id}
                  className={`checkbox-pill ${selectedModels.includes(model.id) ? 'checked' : ''}`}
                >
                  <input
                    type="checkbox"
                    checked={selectedModels.includes(model.id)}
                    onChange={() => toggleModel(model.id)}
                    disabled={loading}
                  />
                  {model.name || model.id}
                </label>
              ))}
            </div>
          )}
        </div>

        <button
          type="submit"
          className="btn btn-primary"
          disabled={loading || !promptText.trim() || selectedModels.length === 0}
        >
          {loading ? 'Generating...' : 'Generate & Compare'}
        </button>
      </form>

      {/* ── Error ──────────────────────────────────────── */}
      {error && (
        <div className="card" style={{ borderColor: 'var(--red)', marginBottom: 20 }}>
          <p style={{ color: 'var(--red)', fontSize: '0.875rem' }}>{error}</p>
        </div>
      )}

      {/* ── Loading ────────────────────────────────────── */}
      {loading && (
        <div className="loading-container">
          <div className="spinner" />
          <p>Querying {selectedModels.length} model{selectedModels.length !== 1 ? 's' : ''} in parallel...</p>
        </div>
      )}

      {/* ── Responses Side-by-Side ────────────────────── */}
      {result && result.responses && result.responses.length > 0 && (
        <>
          <h2 style={{ marginBottom: 12 }}>
            Responses ({result.responses.length})
          </h2>
          <div className="response-grid">
            {result.responses.map((resp) => {
              const isError = resp.response_text?.startsWith('[ERROR]');
              return (
                <div key={resp.id} className="response-card" style={isError ? { opacity: 0.6 } : {}}>
                  <div className="response-card-header">
                    <span className={`model-badge ${getModelBadgeClass(resp.model_name)}`}>
                      {resp.model_name}
                    </span>
                    <div className="response-meta">
                      <span>{resp.token_count || 0} tokens</span>
                      <span>{resp.latency_ms || 0}ms</span>
                    </div>
                  </div>
                  <div className="response-card-body">
                    {isError ? (
                      <p style={{ color: 'var(--red)' }}>{resp.response_text}</p>
                    ) : (
                      resp.response_text || 'No response received.'
                    )}
                  </div>
                  {!isError && (
                    <div className="response-card-footer">
                      {/* Overall Score */}
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                        <span className="form-label" style={{ margin: 0 }}>Overall</span>
                        <StarRating
                          value={scores[resp.id] || 0}
                          onChange={(val) => updateScore(resp.id, val)}
                        />
                      </div>

                      {/* Dimension Scores */}
                      <div className="dimension-scores">
                        {DIMENSION_KEYS.map((dim) => (
                          <div key={dim} className="dimension-item">
                            <span className="dimension-label">{dim}</span>
                            <StarRating
                              value={dimensions[resp.id]?.[dim] || 0}
                              onChange={(val) => updateDimension(resp.id, dim, val)}
                            />
                          </div>
                        ))}
                      </div>

                      {/* Ranking */}
                      <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span className="form-label" style={{ margin: 0 }}>Rank</span>
                        <select
                          className="input"
                          style={{ width: 72 }}
                          value={rankings[resp.id] ?? ''}
                          onChange={(e) => updateRanking(resp.id, e.target.value)}
                        >
                          <option value="">--</option>
                          {result.responses
                            .filter((r) => !r.response_text?.startsWith('[ERROR]'))
                            .map((_, i) => (
                              <option key={i + 1} value={i + 1}>#{i + 1}</option>
                            ))}
                        </select>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* ── Evaluation Submission ──────────────────── */}
          {hasValidResponses && (
            <div className="eval-section">
              <div className="form-group">
                <label className="form-label" htmlFor="eval-feedback">
                  Additional Feedback (optional)
                </label>
                <textarea
                  id="eval-feedback"
                  className="textarea"
                  placeholder="Why did you prefer one response over others?"
                  value={feedback}
                  onChange={(e) => setFeedback(e.target.value)}
                  style={{ minHeight: 72 }}
                  maxLength={5000}
                />
              </div>
              <button
                className="btn btn-success"
                onClick={handleSubmitEvaluation}
                disabled={submittingEval}
              >
                {submittingEval ? 'Submitting...' : 'Submit Evaluation'}
              </button>
            </div>
          )}
        </>
      )}

      {/* ── Toast ──────────────────────────────────────── */}
      {toast && (
        <div className={`toast ${toast.type}`}>
          {toast.message}
        </div>
      )}
    </div>
  );
}
