import { useState, useEffect } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, RadarChart, Radar, PolarGrid,
  PolarAngleAxis, PolarRadiusAxis, Legend, Cell,
} from 'recharts';
import { getMetrics } from '../services/api';

const MODEL_COLORS = {
  'gpt-4o-mini':      '#059669',
  'mock-gpt4':        '#059669',
  'mock-claude':      '#7c3aed',
  'gemini-2.0-flash': '#0891b2',
  'mock-gemini':      '#0891b2',
};

function getColor(model, index) {
  return MODEL_COLORS[model] || ['#6366f1', '#d97706', '#dc2626'][index % 3];
}

function shortenModel(name) {
  if (!name) return '';
  return name.replace('mock-', '').replace('gemini-2.0-', 'Gemini ').replace('gpt-4o-', 'GPT-4o ');
}

export default function DashboardPage() {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    loadMetrics(cancelled);
    return () => { cancelled = true; };
  }, []);

  async function loadMetrics(cancelled = false) {
    setLoading(true);
    setError(null);
    try {
      const data = await getMetrics();
      if (!cancelled) setMetrics(data);
    } catch (err) {
      if (!cancelled) setError(err.message || 'Failed to load metrics. Is the backend running?');
    } finally {
      if (!cancelled) setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner" />
        <p>Loading metrics...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card" style={{ borderColor: 'var(--red)' }}>
        <p style={{ color: 'var(--red)', fontSize: '0.875rem' }}>{error}</p>
        <button className="btn btn-secondary" onClick={() => loadMetrics()} style={{ marginTop: 12 }}>
          Retry
        </button>
      </div>
    );
  }

  if (!metrics) return null;

  const {
    model_leaderboard = [],
    dimension_breakdown = {},
    annotator_agreement = {},
    total_prompts = 0,
    total_responses = 0,
    total_evaluations = 0,
  } = metrics;

  // Chart data
  const scoreChartData = model_leaderboard.map((m) => ({
    name: shortenModel(m.model),
    avgScore: m.avg_score || 0,
    winRate: +((m.win_rate || 0) * 100).toFixed(1),
    totalEvals: m.total_evals || 0,
    fullName: m.model,
  }));

  // Radar chart data
  const radarData = [];
  const dimModels = Object.keys(dimension_breakdown);
  if (dimModels.length > 0) {
    const allDims = new Set();
    dimModels.forEach((model) => {
      if (dimension_breakdown[model]) {
        Object.keys(dimension_breakdown[model]).forEach((dim) => allDims.add(dim));
      }
    });

    allDims.forEach((dim) => {
      const entry = { dimension: dim.charAt(0).toUpperCase() + dim.slice(1) };
      dimModels.forEach((model) => {
        entry[model] = dimension_breakdown[model]?.[dim] || 0;
      });
      radarData.push(entry);
    });
  }

  const hasData = total_evaluations > 0;

  return (
    <div>
      <div className="page-header">
        <h1>Evaluation Dashboard</h1>
        <p>Aggregated metrics from human evaluations.</p>
      </div>

      {/* ── Stats ─────────────────────────────────────── */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{total_prompts}</div>
          <div className="stat-label">Prompts</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{total_responses}</div>
          <div className="stat-label">Responses</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{total_evaluations}</div>
          <div className="stat-label">Evaluations</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">
            {annotator_agreement.cohens_kappa != null
              ? annotator_agreement.cohens_kappa
              : '--'}
          </div>
          <div className="stat-label">Cohen's Kappa</div>
        </div>
      </div>

      {/* ── Agreement ─────────────────────────────────── */}
      {annotator_agreement.interpretation && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h3 className="card-title" style={{ marginBottom: 8 }}>Annotator Agreement</h3>
          <p style={{ fontSize: '0.875rem' }}>{annotator_agreement.interpretation}</p>
          {(annotator_agreement.total_comparisons || 0) > 0 && (
            <p style={{ marginTop: 4, color: 'var(--text-muted)', fontSize: '0.75rem' }}>
              {annotator_agreement.total_comparisons} paired comparisons |
              Observed agreement: {annotator_agreement.observed_agreement}
            </p>
          )}
        </div>
      )}

      {/* ── Leaderboard + Charts ──────────────────────── */}
      {hasData && model_leaderboard.length > 0 ? (
        <>
          <div className="card" style={{ marginBottom: 20 }}>
            <div className="card-header">
              <h3 className="card-title">Model Leaderboard</h3>
              <button className="btn btn-sm btn-secondary" onClick={() => loadMetrics()}>
                Refresh
              </button>
            </div>
            <table className="leaderboard-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Model</th>
                  <th>Avg Score</th>
                  <th></th>
                  <th>Win Rate</th>
                  <th>Evals</th>
                </tr>
              </thead>
              <tbody>
                {model_leaderboard.map((model, i) => (
                  <tr key={model.model}>
                    <td>
                      <span className={`rank-badge ${i === 0 ? 'gold' : i === 1 ? 'silver' : 'bronze'}`}>
                        {i + 1}
                      </span>
                    </td>
                    <td style={{ fontWeight: 600 }}>{model.model}</td>
                    <td>{(model.avg_score || 0).toFixed(1)}/5</td>
                    <td>
                      <div className="score-bar">
                        <div
                          className="score-bar-fill"
                          style={{ width: `${((model.avg_score || 0) / 5) * 100}%` }}
                        />
                      </div>
                    </td>
                    <td>{((model.win_rate || 0) * 100).toFixed(1)}%</td>
                    <td>{model.total_evals || 0}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* ── Charts ────────────────────────────────── */}
          <div style={{ display: 'grid', gridTemplateColumns: radarData.length > 0 ? '1fr 1fr' : '1fr', gap: 16 }}>
            <div className="card">
              <h3 className="card-title" style={{ marginBottom: 16 }}>Average Scores</h3>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={scoreChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="name" stroke="#9ca3af" fontSize={11} />
                  <YAxis domain={[0, 5]} stroke="#9ca3af" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      background: '#fff',
                      border: '1px solid #e5e7eb',
                      borderRadius: '8px',
                      fontSize: '0.8125rem',
                    }}
                  />
                  <Bar dataKey="avgScore" name="Avg Score" radius={[4, 4, 0, 0]}>
                    {scoreChartData.map((entry, index) => (
                      <Cell key={index} fill={getColor(entry.fullName, index)} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {radarData.length > 0 && (
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 16 }}>Dimension Breakdown</h3>
                <ResponsiveContainer width="100%" height={260}>
                  <RadarChart data={radarData}>
                    <PolarGrid stroke="#e5e7eb" />
                    <PolarAngleAxis dataKey="dimension" stroke="#6b7280" fontSize={11} />
                    <PolarRadiusAxis domain={[0, 5]} stroke="#d1d5db" fontSize={9} />
                    {dimModels.map((model, i) => (
                      <Radar
                        key={model}
                        name={shortenModel(model)}
                        dataKey={model}
                        stroke={getColor(model, i)}
                        fill={getColor(model, i)}
                        fillOpacity={0.12}
                        strokeWidth={2}
                      />
                    ))}
                    <Legend wrapperStyle={{ fontSize: '0.75rem' }} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </>
      ) : (
        <div className="empty-state">
          <h3>No evaluations yet</h3>
          <p>Submit some prompts and rate the responses to see metrics here.</p>
        </div>
      )}
    </div>
  );
}
