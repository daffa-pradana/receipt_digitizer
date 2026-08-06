import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "./Layout.css";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: "\u{1F3E0}" },
  { to: "/transactions", label: "Transactions", icon: "\u{1F9FE}" },
  { to: "/upload", label: "Upload", icon: "\u{1F4F7}" },
  { to: "/profile", label: "Profile", icon: "\u{1F464}" },
];

export function Layout() {
  const { user } = useAuth();
  const initials = (user?.name || user?.email || "?").trim().charAt(0).toUpperCase();

  return (
    <div className="layout">
      <aside className="layout-sidebar">
        <div className="layout-brand">
          <span className="layout-brand-mark">Rp</span>
          <span className="layout-brand-name">Buku Kas Digital</span>
        </div>
        <nav className="layout-nav">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) => "layout-nav-item" + (isActive ? " active" : "")}
            >
              <span className="layout-nav-icon" aria-hidden="true">
                {item.icon}
              </span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="layout-user">
          <div className="layout-user-avatar">{initials}</div>
          <div>
            <div className="layout-user-name">{user?.name || user?.email}</div>
            <div className="muted layout-user-email">{user?.email}</div>
          </div>
        </div>
      </aside>

      <main className="layout-main">
        <Outlet />
      </main>

      <nav className="layout-tabbar">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) => "layout-tabbar-item" + (isActive ? " active" : "")}
          >
            <span aria-hidden="true">{item.icon}</span>
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
