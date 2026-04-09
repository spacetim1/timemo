import { useState, useEffect } from "react";
import { api } from "./utils/api";
import LoginPage from "./pages/LoginPage";
import AssessmentPage from "./pages/AssessmentPage";
import ProfileRevealPage from "./pages/ProfileRevealPage";
import ChatPage from "./pages/ChatPage";
import "./App.css";

export default function App() {
  const [screen, setScreen] = useState("loading");
  const [profile, setProfile] = useState(null);
  const [revealData, setRevealData] = useState(null);

  useEffect(() => {
    if (!api.isAuthenticated()) {
      setScreen("login");
      return;
    }
    // Check if user has a profile
    api.getProfile()
      .then((data) => {
        setProfile(data);
        setScreen("chat");
      })
      .catch(() => {
        setScreen("assessment");
      });
  }, []);

  const handleLogin = (token) => {
    api.setToken(token);
    // Check for existing profile
    api.getProfile()
      .then((data) => {
        setProfile(data);
        setScreen("chat");
      })
      .catch(() => {
        setScreen("assessment");
      });
  };

  const handleAssessmentComplete = (data) => {
    setRevealData(data);
    setScreen("reveal");
  };

  const handleRevealContinue = () => {
    api.getProfile().then((data) => {
      setProfile(data);
      setScreen("chat");
    });
  };

  const handleLogout = () => {
    api.logout();
    setProfile(null);
    setScreen("login");
  };

  if (screen === "loading") {
    return (
      <div className="loading-screen">
        <div className="loading-logo">TiMemo</div>
      </div>
    );
  }

  if (screen === "login") {
    return <LoginPage onLogin={handleLogin} />;
  }

  if (screen === "assessment") {
    return <AssessmentPage onComplete={handleAssessmentComplete} />;
  }

  if (screen === "reveal") {
    return <ProfileRevealPage data={revealData} onContinue={handleRevealContinue} />;
  }

  if (screen === "chat" && profile) {
    return <ChatPage profile={profile} onLogout={handleLogout} />;
  }

  return null;
}
