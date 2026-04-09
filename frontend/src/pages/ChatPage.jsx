import { useState, useEffect, useRef } from "react";
import { api } from "../utils/api";

export default function ChatPage({ profile, onLogout }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [currentTask, setCurrentTask] = useState(profile.current_task || "");
  const [taskInput, setTaskInput] = useState("");
  const [editingTask, setEditingTask] = useState(false);
  const [error, setError] = useState("");
  const messagesEndRef = useRef(null);

  // Load today's messages on mount
  useEffect(() => {
    api.getMessages().then((data) => {
      setMessages(data.messages || []);
    }).catch(() => {
      setError("Couldn't load chat history.");
    });
  }, []);

  // Auto-scroll on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMsg = input.trim();
    setInput("");
    setError("");
    setLoading(true);

    // Optimistic append
    const tempMsg = { id: "temp", role: "user", content: userMsg, created_at: new Date().toISOString() };
    setMessages((prev) => [...prev, tempMsg]);

    try {
      const result = await api.sendMessage(userMsg);
      const assistantMsg = {
        id: result.message_id,
        role: "assistant",
        content: result.message,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setError("Something went wrong. Try again.");
      // Remove the optimistic message
      setMessages((prev) => prev.filter((m) => m.id !== "temp"));
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const handleSetTask = async () => {
    if (!taskInput.trim()) return;
    try {
      await api.updateTask(taskInput.trim());
      setCurrentTask(taskInput.trim());
      setTaskInput("");
      setEditingTask(false);
    } catch {
      setError("Couldn't save task.");
    }
  };

  const handleCompleteTask = async () => {
    // Send a celebration message through chat
    setInput(`I finished: ${currentTask}`);
    try {
      await api.updateTask(null);
      setCurrentTask("");
    } catch {
      setError("Couldn't clear task.");
    }
  };

  const handleClearTask = async () => {
    try {
      await api.updateTask(null);
      setCurrentTask("");
    } catch {
      setError("Couldn't clear task.");
    }
  };

  const handleFeedback = async (messageId, rating) => {
    try {
      await api.submitFeedback(messageId, rating);
    } catch {
      // Silent fail for feedback
    }
  };

  const formatTime = (iso) => {
    const d = new Date(iso);
    return d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  };

  return (
    <div className="chat-layout">
      {/* Sidebar */}
      <aside className="chat-sidebar">
        <div className="sidebar-section">
          <p className="sidebar-label">YOUR PROFILE</p>
          <p className="sidebar-profile-name">{profile.profile_label}</p>
          <p className="sidebar-scores">
            C: {Math.round((profile.big_five?.conscientiousness || 0) * 100)}%
            {" · "}
            N: {Math.round((profile.big_five?.neuroticism || 0) * 100)}%
          </p>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">CURRENT TASK</p>
          {currentTask ? (
            <div className="task-card">
              <p className="task-text">{currentTask}</p>
              <div className="task-actions">
                <button className="btn-small" onClick={handleCompleteTask}>Done</button>
                <button className="btn-small" onClick={handleClearTask}>Clear</button>
              </div>
            </div>
          ) : editingTask ? (
            <div className="task-input-row">
              <input
                type="text"
                placeholder="What are you working on?"
                value={taskInput}
                onChange={(e) => setTaskInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSetTask()}
                autoFocus
              />
              <button className="btn-small" onClick={handleSetTask}>Set</button>
            </div>
          ) : (
            <button className="btn-secondary task-set-btn" onClick={() => setEditingTask(true)}>
              Set a task
            </button>
          )}
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">CORE GOALS</p>
          {(profile.core_goals || []).map((goal, i) => (
            <p key={i} className="sidebar-goal">{goal}</p>
          ))}
          {(!profile.core_goals || profile.core_goals.length === 0) && (
            <p className="sidebar-goal muted">No goals set yet</p>
          )}
        </div>

        <div className="sidebar-footer">
          <button className="btn-secondary" onClick={onLogout}>Log out</button>
        </div>
      </aside>

      {/* Chat area */}
      <main className="chat-main">
        <header className="chat-header">
          <div className="chat-header-left">
            <div className="timemo-avatar">Ti</div>
            <span className="chat-header-name">TiMemo</span>
          </div>
          <span className="chat-header-date">
            {new Date().toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" })}
          </span>
        </header>

        <div className="chat-messages">
          {messages.length === 0 && !loading && (
            <div className="chat-empty">
              <p>No messages yet today. Say hi to TiMemo.</p>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={msg.id || i} className={`message-row ${msg.role}`}>
              {msg.role === "assistant" && <div className="timemo-avatar small">Ti</div>}
              <div className={`message-bubble ${msg.role}`}>
                <p className="message-text">{msg.content}</p>
                <span className="message-time">{formatTime(msg.created_at)}</span>
                {msg.role === "assistant" && msg.id && msg.id !== "temp" && (
                  <div className="feedback-buttons">
                    <button
                      className="feedback-btn"
                      onClick={() => handleFeedback(msg.id, "positive")}
                      title="Helpful"
                    >
                      ↑
                    </button>
                    <button
                      className="feedback-btn"
                      onClick={() => handleFeedback(msg.id, "negative")}
                      title="Not helpful"
                    >
                      ↓
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message-row assistant">
              <div className="timemo-avatar small">Ti</div>
              <div className="message-bubble assistant typing">
                <span className="typing-dots">...</span>
              </div>
            </div>
          )}

          {error && (
            <div className="system-message">
              <p>{error}</p>
              <button className="btn-small" onClick={() => setError("")}>Dismiss</button>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        <div className="chat-input-area">
          <input
            type="text"
            className="chat-input"
            placeholder="Message TiMemo..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={loading}
          />
          <button
            className="btn-send"
            onClick={sendMessage}
            disabled={!input.trim() || loading}
          >
            Send
          </button>
        </div>
      </main>
    </div>
  );
}
