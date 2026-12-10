
import { useState } from "react";
import {
  LayoutDashboard,
  CalendarDays,
  Users,
  MessageCircle,
  Stethoscope,
  Menu,
  X,
  HeartPulse,
  Clock,
  UserRound,
  ArrowRight
} from "lucide-react";

import "./App.css";

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [menuOpen, setMenuOpen] = useState(false);

  const menuItems = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Appointments", icon: CalendarDays },
    { name: "Doctors", icon: Stethoscope },
    { name: "Patients", icon: Users },
    { name: "AI Assistant", icon: MessageCircle }
  ];

  return (
    <div className="app-container">

      {/* Sidebar */}
      <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
        <div className="brand">
          <HeartPulse size={30} />
          <h2>HealthAssist AI</h2>
          <button className="close-menu" onClick={() => setMenuOpen(false)}>
            <X />
          </button>
        </div>

        <p className="menu-heading">MAIN MENU</p>

        <nav>
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? "active" : ""
                }`}
                onClick={() => {
                  setActivePage(item.name);
                  setMenuOpen(false);
                }}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <HeartPulse size={24} />
          <p>Your healthcare assistance platform</p>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">

        <header className="topbar">
          <button className="menu-toggle" onClick={() => setMenuOpen(!menuOpen)}>
            <Menu />
          </button>

          <div>
            <h3>{activePage}</h3>
            <p>Welcome to HealthAssist AI</p>
          </div>

          <div className="profile">
            <UserRound size={22} />
            <span>Admin</span>
          </div>
        </header>

        <section className="content-area">

          <div className="welcome-section">
            <div>
              <h1>Healthcare made simpler.</h1>
              <p>
                Manage appointments and get healthcare service assistance
                with AI.
              </p>
            </div>

            <div className="welcome-icon">
              <HeartPulse size={65} />
            </div>
          </div>

          <h2 className="section-title">Overview</h2>

          <div className="stats-grid">

            <div className="stat-card">
              <div className="stat-icon blue">
                <CalendarDays />
              </div>
              <p>Total Appointments</p>
              <h2>128</h2>
              <span>Demo data</span>
            </div>

            <div className="stat-card">
              <div className="stat-icon green">
                <Users />
              </div>
              <p>Total Patients</p>
              <h2>86</h2>
              <span>Demo data</span>
            </div>

            <div className="stat-card">
              <div className="stat-icon orange">
                <Clock />
              </div>
              <p>Pending Requests</p>
              <h2>12</h2>
              <span>Demo data</span>
            </div>

            <div className="stat-card">
              <div className="stat-icon purple">
                <MessageCircle />
              </div>
              <p>AI Conversations</p>
              <h2>245</h2>
              <span>Demo data</span>
            </div>

          </div>

          <div className="bottom-grid">

            <div className="panel">
              <h2>Quick Actions</h2>

              <button
                className="action-button"
                onClick={() => setActivePage("Appointments")}
              >
                <CalendarDays />
                Book an Appointment
                <ArrowRight />
              </button>

              <button
                className="action-button"
                onClick={() => setActivePage("Doctors")}
              >
                <Stethoscope />
                Find a Doctor
                <ArrowRight />
              </button>

              <button
                className="action-button"
                onClick={() => setActivePage("AI Assistant")}
              >
                <MessageCircle />
                Ask AI Assistant
                <ArrowRight />
              </button>
            </div>

            <div className="panel assistance-panel">
              <div className="assistant-icon">
                <MessageCircle size={32} />
              </div>

              <h2>Need assistance?</h2>

              <p>
                Our AI assistant can help you with hospital services,
                appointment information and general queries.
              </p>

              <button
                className="chat-button"
                onClick={() => setActivePage("AI Assistant")}
              >
                Start Conversation <ArrowRight size={17} />
              </button>
            </div>

          </div>

          <footer>
            HealthAssist AI © 2026 | Healthcare Service Assistance Platform
          </footer>

        </section>
      </main>
    </div>
  );
}

export default App;
