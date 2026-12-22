
import { useState } from "react";
import { loginUser, registerUser } from "../services/authService";

function Login({ onLogin }) {
  const [isRegistering, setIsRegistering] = useState(false);

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();

    setError("");
    setLoading(true);

    try {
      let user;

      if (isRegistering) {
        user = await registerUser(name, email, phone, password);
      } else {
        user = await loginUser(email, password);
      }

      onLogin(user);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        (isRegistering
          ? "Registration failed. Please try again."
          : "Login failed. Please check your email and password.")
      );
    } finally {
      setLoading(false);
    }
  };

  const switchMode = () => {
    setIsRegistering(!isRegistering);
    setError("");
    setName("");
    setEmail("");
    setPhone("");
    setPassword("");
  };

  return (
    <div style={styles.container}>
      <form onSubmit={handleSubmit} style={styles.card}>
        <h1 style={styles.heading}>HealthAssist AI</h1>

        <p style={styles.subtitle}>
          {isRegistering
            ? "Create your patient account"
            : "Sign in to your account"}
        </p>

        {error && <p style={styles.error}>{error}</p>}

        {isRegistering && (
          <>
            <label style={styles.label}>Full name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Enter your full name"
              minLength={2}
              maxLength={100}
              required
              style={styles.input}
            />

            <label style={styles.label}>Phone number (optional)</label>
            <input
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="Enter your phone number"
              style={styles.input}
            />
          </>
        )}

        <label style={styles.label}>Email address</label>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Enter your email"
          required
          style={styles.input}
        />

        <label style={styles.label}>Password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Enter your password"
          minLength={8}
          required
          style={styles.input}
        />

        {isRegistering && (
          <p style={styles.hint}>
            Password must contain at least 8 characters.
          </p>
        )}

        <button type="submit" disabled={loading} style={styles.button}>
          {loading
            ? isRegistering
              ? "Creating account..."
              : "Signing in..."
            : isRegistering
              ? "Create Account"
              : "Login"}
        </button>

        <p style={styles.switchText}>
          {isRegistering
            ? "Already have an account?"
            : "New patient?"}

          <button
            type="button"
            onClick={switchMode}
            style={styles.switchButton}
          >
            {isRegistering ? "Login here" : "Create an account"}
          </button>
        </p>
      </form>
    </div>
  );
}

const styles = {
  container: {
    minHeight: "100vh",
    display: "flex",
    justifyContent: "center",
    alignItems: "center",
    background: "#f3f6fb",
    padding: "20px",
  },
  card: {
    width: "100%",
    maxWidth: "420px",
    padding: "35px",
    background: "white",
    borderRadius: "14px",
    boxShadow: "0 5px 25px rgba(0,0,0,0.08)",
  },
  heading: {
    textAlign: "center",
    color: "#2563eb",
    marginBottom: "8px",
  },
  subtitle: {
    textAlign: "center",
    color: "#64748b",
    marginBottom: "28px",
  },
  label: {
    display: "block",
    marginBottom: "8px",
    fontWeight: "600",
  },
  input: {
    width: "100%",
    padding: "12px",
    marginBottom: "20px",
    border: "1px solid #cbd5e1",
    borderRadius: "7px",
    boxSizing: "border-box",
  },
  button: {
    width: "100%",
    padding: "13px",
    background: "#2563eb",
    color: "white",
    border: "none",
    borderRadius: "7px",
    cursor: "pointer",
    fontWeight: "600",
  },
  error: {
    color: "#dc2626",
    background: "#fee2e2",
    padding: "10px",
    borderRadius: "6px",
  },
  hint: {
    color: "#64748b",
    fontSize: "13px",
    marginTop: "-12px",
    marginBottom: "18px",
  },
  switchText: {
    textAlign: "center",
    marginTop: "22px",
    color: "#64748b",
  },
  switchButton: {
    background: "none",
    border: "none",
    color: "#2563eb",
    fontWeight: "600",
    cursor: "pointer",
    marginLeft: "5px",
  },
};

export default Login;
