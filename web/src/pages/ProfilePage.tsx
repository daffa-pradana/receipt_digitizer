import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "./ProfilePage.css";

export function ProfilePage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const initials = (user?.name || user?.email || "?").trim().charAt(0).toUpperCase();

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <div>
      <header className="page-header">
        <h1>Profile</h1>
        <p className="muted">Your account details.</p>
      </header>

      <div className="card profile-card">
        <div className="profile-avatar">{initials}</div>
        <div>
          <div className="profile-name">{user?.name || "—"}</div>
          <div className="muted">{user?.email}</div>
        </div>
      </div>

      <div className="card profile-settings">
        <h2 className="section-title">Settings</h2>
        <div className="profile-setting-row">
          <span>Currency</span>
          <span className="badge">IDR (Rp)</span>
        </div>
      </div>

      <button className="btn btn-secondary profile-logout" onClick={handleLogout}>
        Log out
      </button>
    </div>
  );
}
