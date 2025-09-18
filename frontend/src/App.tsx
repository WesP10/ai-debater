import React, { useState } from 'react';
import './App.css';

function App() {
  const [question, setQuestion] = useState('');
  const [debateId, setDebateId] = useState<string | null>(null);
  const [agents, setAgents] = useState<string[]>([]);
  const [agentRoles, setAgentRoles] = useState<string[]>([]);
  const [turns, setTurns] = useState<any[]>([]);
  const [debateStatus, setDebateStatus] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [debateLoading, setDebateLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedTurns, setExpandedTurns] = useState<Set<number>>(new Set());
  const [agentSummaries, setAgentSummaries] = useState<string[]>([]);
  const [turnSummaries, setTurnSummaries] = useState<{ [key: number]: string }>({});

  const generateAISummary = async (text: string): Promise<string> => {
    try {
      const response = await fetch('http://localhost:8000/summarize', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text }),
      });

      if (!response.ok) {
        throw new Error('Failed to generate summary');
      }

      const data = await response.json();
      return data.summary;
    } catch (err) {
      console.error('Summary generation failed:', err);
      // Fallback to simple truncation
      return text.length > 100 ? text.substring(0, 100) + '...' : text;
    }
  };

  const summarizeResponse = (response: string): string => {
    // Simple summarization - take first sentence or first ~100 characters
    const sentences = response.split(/[.!?]+/);
    const firstSentence = sentences[0]?.trim();
    
    if (firstSentence && firstSentence.length > 20) {
      return firstSentence + (firstSentence.endsWith('.') ? '' : '.');
    }
    
    // Fallback to character limit
    return response.length > 100 ? response.substring(0, 100) + '...' : response;
  };

  const toggleExpanded = (turnIndex: number) => {
    const newExpanded = new Set(expandedTurns);
    if (newExpanded.has(turnIndex)) {
      newExpanded.delete(turnIndex);
    } else {
      newExpanded.add(turnIndex);
    }
    setExpandedTurns(newExpanded);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/debate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ question }),
      });

      if (!response.ok) {
        throw new Error('Failed to create debate');
      }

      const data = await response.json();
      setDebateId(data.debate_id);
      setAgents(data.agents);
      setAgentRoles(data.agent_roles || ['Agent A', 'Agent B']);
      setTurns([]);
      setDebateStatus('active');

      // Generate AI summaries for agents
      const summaries = await Promise.all(
        data.agents.map((agent: string) => generateAISummary(agent))
      );
      setAgentSummaries(summaries);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const takeTurn = async () => {
    if (!debateId) return;
    
    setDebateLoading(true);
    setError(null);

    // Add loading turn to show immediate feedback
    const loadingTurn = {
      agent: turns.length % 2,
      response: '',
      loading: true
    };
    setTurns(prev => [...prev, loadingTurn]);

    try {
      const response = await fetch(`http://localhost:8000/debate/${debateId}/turn`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error('Failed to take turn');
      }

      const data = await response.json();
      
      // Generate AI summary for the response
      const summary = await generateAISummary(data.response);
      
      // Remove loading turn and add real response
      setTurns(prev => {
        const newTurns = [...prev];
        newTurns[newTurns.length - 1] = { agent: data.agent, response: data.response };
        return newTurns;
      });
      
      // Store the AI-generated summary
      setTurnSummaries(prev => ({
        ...prev,
        [turns.length]: summary
      }));
      
      setDebateStatus(data.status);
    } catch (err) {
      // Remove loading turn on error
      setTurns(prev => prev.slice(0, -1));
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setDebateLoading(false);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>AI Debate Arena</h1>
        <p className="subtitle">Watch AI agents engage in intelligent debates</p>
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Enter your debate question..."
            disabled={loading}
          />
          <button type="submit" disabled={loading}>
            {loading ? 'Creating Debate...' : 'Start Debate'}
          </button>
        </form>
        {error && <div className="error-message">{error}</div>}
        {debateId && (
          <div className="success-section">
            <h2>✨ Debate Created!</h2>
            <div className="debate-id">ID: {debateId}</div>
            <div className="agents-section">
              <h3>Meet Your Debate Agents</h3>
              <ul className="agents-list">
                {agents.map((agent, index) => (
                  <li key={index} className="agent-item">
                    <div className="agent-role">Agent {index === 0 ? 'A' : 'B'}: {agentRoles[index] || `Position ${index + 1}`}</div>
                    <div className="agent-summary">
                      {agentSummaries[index] || 'Generating summary...'}
                    </div>
                    {expandedTurns.has(-1 - index) && (
                      <div className="agent-full">{agent}</div>
                    )}
                    <button 
                      className="expand-toggle"
                      onClick={() => toggleExpanded(-1 - index)}
                    >
                      {expandedTurns.has(-1 - index) ? '▲ Show Less' : '▼ Show More'}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
            
            {turns.length > 0 && (
              <div className="debate-viewer">
                <h3>Live Debate</h3>
                <div className="debate-transcript">
                  {turns.map((turn, index) => (
                    <div key={index} className={`turn turn-agent-${turn.agent}`}>
                      <div className="turn-header">
                        <span className="agent-avatar">🤖</span>
                        <span className="agent-name">Agent {turn.agent === 0 ? 'A' : 'B'}</span>
                        <span className="turn-number">Turn {index + 1}</span>
                      </div>
                      <div className="turn-content">
                        {turn.loading ? (
                          <div className="turn-loading">
                            <span>Agent {turn.agent === 0 ? 'A' : 'B'} is thinking</span>
                            <div className="loading-dots">
                              <span></span>
                              <span></span>
                              <span></span>
                            </div>
                          </div>
                        ) : (
                          <>
                            <div className="turn-summary">
                              {turnSummaries[index] || summarizeResponse(turn.response)}
                            </div>
                            {expandedTurns.has(index) && (
                              <div className="turn-full">
                                {turn.response}
                              </div>
                            )}
                            <button 
                              className="expand-toggle"
                              onClick={() => toggleExpanded(index)}
                            >
                              {expandedTurns.has(index) ? '▲ Show Less' : '▼ Show More'}
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="debate-controls">
              <button 
                onClick={takeTurn} 
                disabled={debateLoading || debateStatus === 'completed'}
                className="debate-button"
              >
                {debateLoading ? 'Generating Response...' : 'Take Turn'}
              </button>
              {debateStatus === 'completed' && (
                <p className="debate-status">🏁 Debate Completed!</p>
              )}
            </div>
          </div>
        )}
      </header>
    </div>
  );
}

export default App;
