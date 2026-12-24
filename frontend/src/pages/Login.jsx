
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
    <div className="login-page">

      <div className="login-card">

        <div className="login-brand">
          <h1>HealthAssist AI</h1>
          <p>Your Healthcare, Simplified.</p>
        </div>

        <h2 className="login-title">
          {isRegistering ? "Create Account" : "Welcome Back"}
        </h2>

        <p className="login-subtitle">
          {isRegistering
            ? "Create your patient account to get started."
            : "Sign in to access your healthcare dashboard."}
        </p>

        {error && (
          <div className="login-error">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>

          {isRegistering && (
            <>
              <label>Full Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Enter your full name"
                minLength={2}
                maxLength={100}
                required
              />

              <label>Phone Number (Optional)</label>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="Enter your phone number"
              />
            </>
          )}

          <label>Email Address</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Enter your email address"
            required
          />

          <label>Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            minLength={8}
            required
          />

          {isRegistering && (
            <p className="login-hint">
              Password must contain at least 8 characters.
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="login-submit-button"
          >
            {loading
              ? isRegistering
                ? "Creating account..."
                : "Signing in..."
              : isRegistering
                ? "Create Account"
                : "Login"}
          </button>

        </form>

        <div className="login-switch">
          {isRegistering
            ? "Already have an account?"
            : "New patient?"}

          <button
            type="button"
            onClick={switchMode}
          >
            {isRegistering ? "Login here" : "Create an account"}
          </button>
        </div>

        <p className="login-footer">
          Secure Healthcare Assistance
        </p>

      </div>

    </div>
  );
}

export default Login;
