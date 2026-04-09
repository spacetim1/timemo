export default function ProfileRevealPage({ data, onContinue }) {
  const { profile_label, profile_reveal, big_five } = data;

  const profileColors = {
    "The Perfectionist": { bg: "#EEEDFE", text: "#3C3489", accent: "#534AB7" },
    "The Dreamer": { bg: "#FAEEDA", text: "#633806", accent: "#BA7517" },
    "The Reliable": { bg: "#E1F5EE", text: "#04342C", accent: "#0F6E56" },
  };

  const colors = profileColors[profile_label] || profileColors["The Reliable"];

  return (
    <div className="assessment-container">
      <div className="assessment-card">
        <p className="assessment-step">YOUR TIMEMO STYLE</p>

        <div className="profile-reveal-box" style={{ background: colors.bg }}>
          <h2 style={{ color: colors.text, fontSize: 24, margin: "0 0 8px", fontWeight: 600 }}>
            {profile_label}
          </h2>
          <p style={{ color: colors.accent, fontSize: 14, lineHeight: 1.6, margin: 0 }}>
            {profile_reveal.body}
          </p>
        </div>

        <div className="big-five-scores">
          <p className="scores-label">Your Big Five scores</p>
          <div className="scores-grid">
            {Object.entries(big_five).map(([trait, score]) => (
              <div key={trait} className="score-item">
                <div className="score-bar-container">
                  <div
                    className="score-bar-fill"
                    style={{ width: `${score * 100}%`, background: colors.accent }}
                  />
                </div>
                <span className="score-trait">{trait}</span>
                <span className="score-value">{Math.round(score * 100)}%</span>
              </div>
            ))}
          </div>
        </div>

        <button className="btn-primary" onClick={onContinue}>
          {profile_reveal.cta}
        </button>
      </div>
    </div>
  );
}
