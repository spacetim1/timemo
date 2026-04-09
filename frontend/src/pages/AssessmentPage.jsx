import { useState, useEffect } from "react";
import { api } from "../utils/api";

const LIKERT_LABELS = ["Disagree strongly", "Disagree", "Neutral", "Agree", "Agree strongly"];

export default function AssessmentPage({ onComplete }) {
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [currentQ, setCurrentQ] = useState(0);
  const [coreGoals, setCoreGoals] = useState([""]);
  const [phase, setPhase] = useState("questions"); // "questions" or "goals"
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getQuestions().then((data) => setQuestions(data.questions));
  }, []);

  const handleAnswer = (value) => {
    setAnswers({ ...answers, [currentQ]: value });
    if (currentQ < questions.length - 1) {
      setTimeout(() => setCurrentQ(currentQ + 1), 200);
    } else {
      setTimeout(() => setPhase("goals"), 300);
    }
  };

  const handleAddGoal = () => {
    if (coreGoals.length < 5) setCoreGoals([...coreGoals, ""]);
  };

  const handleGoalChange = (i, val) => {
    const updated = [...coreGoals];
    updated[i] = val;
    setCoreGoals(updated);
  };

  const handleRemoveGoal = (i) => {
    setCoreGoals(coreGoals.filter((_, idx) => idx !== i));
  };

  const handleSubmit = async () => {
    setLoading(true);
    setError("");
    const answerList = questions.map((_, i) => answers[i] || 3);
    const goals = coreGoals.filter((g) => g.trim());

    try {
      const result = await api.submitAssessment(answerList, goals);
      onComplete(result);
    } catch (err) {
      setError(err.message || "Could not save your profile. Please try again.");
      setLoading(false);
    }
  };

  if (!questions.length) {
    return <div className="loading-screen"><div className="loading-logo">Loading...</div></div>;
  }

  if (phase === "goals") {
    return (
      <div className="assessment-container">
        <div className="assessment-card">
          <p className="assessment-step">STEP 2 OF 2</p>
          <h2 className="assessment-title">What are your core goals?</h2>
          <p className="assessment-subtitle">
            These help TiMemo connect your daily tasks to what matters most to you.
          </p>

          <div className="goals-list">
            {coreGoals.map((goal, i) => (
              <div key={i} className="goal-row">
                <input
                  type="text"
                  placeholder={`Goal ${i + 1}...`}
                  value={goal}
                  onChange={(e) => handleGoalChange(i, e.target.value)}
                />
                {coreGoals.length > 1 && (
                  <button className="goal-remove" onClick={() => handleRemoveGoal(i)}>×</button>
                )}
              </div>
            ))}
            {coreGoals.length < 5 && (
              <button className="btn-secondary" onClick={handleAddGoal}>
                Add another goal
              </button>
            )}
          </div>

          {error && <p className="auth-error">{error}</p>}

          <button
            className="btn-primary"
            onClick={handleSubmit}
            disabled={loading}
          >
            {loading ? "Analyzing..." : "See my profile"}
          </button>
        </div>
      </div>
    );
  }

  const q = questions[currentQ];

  return (
    <div className="assessment-container">
      <div className="assessment-card">
        <p className="assessment-step">STEP 1 OF 2</p>
        <h2 className="assessment-title">Get to know you</h2>
        <p className="assessment-subtitle">
          Rate how much each statement describes you. There are no right answers.
        </p>

        <div className="progress-bar">
          <div
            className="progress-fill"
            style={{ width: `${((currentQ + 1) / questions.length) * 100}%` }}
          />
        </div>

        <div className="question-container">
          <p className="question-text">{q.text}</p>

          <div className="likert-scale">
            {[1, 2, 3, 4, 5].map((val) => (
              <button
                key={val}
                className={`likert-btn ${answers[currentQ] === val ? "selected" : ""}`}
                onClick={() => handleAnswer(val)}
              >
                <span className="likert-number">{val}</span>
                <span className="likert-label">{LIKERT_LABELS[val - 1]}</span>
              </button>
            ))}
          </div>
        </div>

        <p className="question-counter">{currentQ + 1} of {questions.length}</p>
      </div>
    </div>
  );
}
