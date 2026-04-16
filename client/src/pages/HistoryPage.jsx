import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { listPrompts } from '../services/api';

export default function HistoryPage() {
  const [prompts, setPrompts] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    loadPrompts();
  }, []);

  async function loadPrompts() {
    setLoading(true);
    try {
      const data = await listPrompts(0, 50);
      setPrompts(data);
    } catch (err) {
      console.error('Failed to load prompts:', err);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner" />
        <p>Loading prompt history...</p>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <h1>Prompt History</h1>
        <p>View past prompts and their LLM responses.</p>
      </div>

      {prompts.length === 0 ? (
        <div className="empty-state">
          <h3>No prompts yet</h3>
          <p>Go to the Evaluate tab to submit your first prompt.</p>
        </div>
      ) : (
        <div className="prompt-list">
          {prompts.map((prompt) => (
            <div
              key={prompt.id}
              className="prompt-list-item"
              onClick={() => navigate(`/prompt/${prompt.id}`)}
            >
              <span className="prompt-text-preview">{prompt.text}</span>
              <div className="prompt-meta">
                <span>{prompt.response_count} responses</span>
                <span>{new Date(prompt.created_at).toLocaleDateString()}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
