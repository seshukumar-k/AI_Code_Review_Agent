import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000/api/v1";
const REVIEW_URL = `${API_URL}/reviews/code`;

type AuthMode = "login" | "signup";
type IntroPhase = "left" | "center";

type ReviewFinding = {
  category?: string;
  severity?: string;
  title?: string;
  description?: string;
  suggestion?: string;
  line_number?: number | null;
};

type ReviewResult = {
  review_id?: number;
  review_type?: string;
  status?: string;
  summary?: string;
  findings: ReviewFinding[];
};

type User = {
  id: number;
  full_name: string;
  username: string | null;
  email: string;
  avatar_url: string | null;
};

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [authMode, setAuthMode] = useState<AuthMode>("signup");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState("");

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [currentUser, setCurrentUser] = useState<User | null>(null);

  const [introPhase, setIntroPhase] = useState<IntroPhase>("left");
  const [eyePosition, setEyePosition] = useState({ x: 0, y: 0 });
  const [ghostLeaving, setGhostLeaving] = useState(false);
  const [showLetsGo, setShowLetsGo] = useState(false);

  const ghostFaceRef = useRef<HTMLDivElement>(null);

  const [code, setCode] = useState(
`def calculate_total(price, quantity):
    total = price * quantity
    return total

print(calculate_total(100, 5))`
  );

  const [review, setReview] = useState<ReviewResult | null>(null);
  const [reviewed, setReviewed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reviewCount, setReviewCount] = useState(0);
  const [activePage, setActivePage] = useState("Overview");

  useEffect(() => {
    if (isAuthenticated) return;

    const timer = window.setTimeout(() => {
      setIntroPhase("center");
    }, 900);

    return () => window.clearTimeout(timer);
  }, [isAuthenticated]);

  useEffect(() => {
    if (isAuthenticated) return;

    const handleMouseMove = (event: MouseEvent) => {
      const face = ghostFaceRef.current;
      if (!face) return;

      const rect = face.getBoundingClientRect();
      const centerX = rect.left + rect.width / 2;
      const centerY = rect.top + rect.height / 2;

      const angle = Math.atan2(
        event.clientY - centerY,
        event.clientX - centerX
      );

      const distance = 4;

      setEyePosition({
        x: Math.cos(angle) * distance,
        y: Math.sin(angle) * distance,
      });
    };

    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, [isAuthenticated]);

  // Signup and login
  const handleAuthSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setAuthError("");

    if (authMode === "signup" && name.trim().length < 2) {
      setAuthError("Please enter your full name.");
      return;
    }

    if (password.length < 8) {
      setAuthError("Password must contain at least 8 characters.");
      return;
    }

    setAuthLoading(true);

    try {
      const endpoint =
        authMode === "signup"
          ? `${API_URL}/users/signup`
          : `${API_URL}/users/login`;

      const payload =
        authMode === "signup"
          ? {
              full_name: name.trim(),
              email: email.trim().toLowerCase(),
              password,
            }
          : {
              email: email.trim().toLowerCase(),
              password,
            };

      const response = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Authentication failed. Please try again."
        );
      }

      if (authMode === "signup") {
        setAuthMode("login");
        setPassword("");
        setAuthError("");
        setAuthLoading(false);
        return;
      }

      if (!data.access_token || !data.user) {
        throw new Error("Login response did not contain an access token.");
      }

      localStorage.setItem("revora_access_token", data.access_token);
      setCurrentUser(data.user);
      setName(data.user.full_name || data.user.username || "Developer");
      setAuthLoading(false);

      setShowLetsGo(true);

      window.setTimeout(() => {
        setGhostLeaving(true);
      }, 1900);

      window.setTimeout(() => {
        setShowLetsGo(false);
        setIsAuthenticated(true);
        setGhostLeaving(false);
      }, 3000);
    } catch (err) {
      setAuthError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the server."
      );
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("revora_access_token");
    setIsAuthenticated(false);
    setAuthMode("login");
    setName("");
    setEmail("");
    setPassword("");
    setCurrentUser(null);
    setAuthError("");
    setShowLetsGo(false);
    setGhostLeaving(false);
    setIntroPhase("left");
    setEyePosition({ x: 0, y: 0 });
  };

  // AI code review
  const handleReview = async () => {
    if (!code.trim() || loading) return;

    setLoading(true);
    setError("");
    setReview(null);
    setReviewed(false);

    try {
      const token = localStorage.getItem("revora_access_token");

      const response = await fetch(REVIEW_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          code,
          language: "python",
          filename: "main.py",
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to complete code review.");
      }

      const rawReview = data.review ?? data;
      let reviewData: any = rawReview;

      if (typeof rawReview === "string") {
        try {
          reviewData = JSON.parse(rawReview);
        } catch {
          reviewData = { summary: rawReview, findings: [] };
        }
      }

      setReview({
        ...reviewData,
        findings: Array.isArray(reviewData?.findings)
          ? reviewData.findings
          : [],
      });

      setReviewed(true);
      setReviewCount((count) => count + 1);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  // Ghost mascot
  const renderGhost = (trackMouse = false) => (
    <div
      className={`auth-mascot-area ghost-${introPhase} ${
        ghostLeaving ? "ghost-leaving" : ""
      }`}
    >
      <div className="auth-ghost-scene">
        <div className="mascot-scene">
          <div className="cute-ghost">
            <div className="ghost-halo" />
            <div className="ghost-character">
              <div className="ghost-shine" />

              <div
                className="ghost-face"
                ref={trackMouse ? ghostFaceRef : undefined}
              >
                <span
                  className="ghost-eye eye-left"
                  style={
                    trackMouse
                      ? {
                          transform: `translate(${eyePosition.x}px, ${eyePosition.y}px)`,
                        }
                      : undefined
                  }
                />

                <span
                  className="ghost-eye eye-right"
                  style={
                    trackMouse
                      ? {
                          transform: `translate(${eyePosition.x}px, ${eyePosition.y}px)`,
                        }
                      : undefined
                  }
                />

                <span className="ghost-blush blush-left" />
                <span className="ghost-blush blush-right" />
                <span className="ghost-mouth" />
              </div>

              <div className="ghost-arm arm-left" />
              <div className="ghost-arm arm-right" />
            </div>
            <div className="ghost-shadow" />
          </div>

          <div className="mini-ghost mini-one"><span>•</span></div>
          <div className="mini-ghost mini-two"><span>•</span></div>
          <span className="magic-star star-one">✦</span>
          <span className="magic-star star-two">✧</span>
          <span className="magic-star star-three">✦</span>
          <span className="magic-star star-four">✧</span>
        </div>
      </div>
    </div>
  );

  // Login / signup page
  if (!isAuthenticated) {
    return (
      <div className="auth-page">
        <div className="auth-background-glow" />

        <div className="auth-card">
          <div className="auth-brand">
            <div className="sidebar-logo">✦</div>
            <div className="sidebar-brand-name">
              Revora <span>AI</span>
            </div>
          </div>

          <div className="auth-mascot-area-wrapper">
            {renderGhost(true)}
          </div>

          <div className="auth-heading">
            <div className="eyebrow">✦ AI-POWERED CODE REVIEW</div>

            <h1>
              {authMode === "login" ? "Welcome Back!" : "Create Account"}
            </h1>

            <p>
              {authMode === "login"
                ? "Your code review workspace is waiting for you."
                : "Join Revora AI and write better, safer code."}
            </p>
          </div>

          <form className="auth-form" onSubmit={handleAuthSubmit}>
            {authMode === "signup" && (
              <label>
                Full Name
                <input
                  type="text"
                  placeholder="Enter your name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  minLength={2}
                  maxLength={100}
                  required
                />
              </label>
            )}

            <label>
              Email Address
              <input
                type="email"
                placeholder="Enter your email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </label>

            <label>
              Password
              <input
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                minLength={8}
                maxLength={128}
                required
              />
            </label>

            {authError && <div className="auth-error">{authError}</div>}

            <button
              className="auth-submit"
              type="submit"
              disabled={authLoading}
            >
              {authLoading
                ? "Please wait..."
                : authMode === "login"
                ? "Login"
                : "Create Account"}
              <span>→</span>
            </button>
          </form>

          <div className="auth-switch">
            {authMode === "login"
              ? "Don't have an account?"
              : "Already have an account?"}

            <button
              type="button"
              onClick={() => {
                setAuthMode(authMode === "login" ? "signup" : "login");
                setAuthError("");
              }}
            >
              {authMode === "login" ? "Sign Up" : "Login"}
            </button>
          </div>

          <div className="auth-footer">
            © 2026 Revora AI · Review Smarter. Build Safer.
          </div>
        </div>

        {showLetsGo && (
          <div className="lets-go-overlay">
            <div className="lets-go-content">
              <h1>LET'S GO..!</h1>
              <p>Your code deserves a clean review.</p>
            </div>
          </div>
        )}
      </div>
    );
  }

  // Main dashboard
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="sidebar-logo">✦</div>
          <div className="sidebar-brand-name">
            Revora <span>AI</span>
          </div>
        </div>

        <div className="nav-section-label">WORKSPACE</div>

        <nav className="navigation">
          {[
            ["Overview", "▦"],
            ["Code Reviews", "⌘"],
            ["Repositories", "▤"],
            ["Review History", "◷"],
          ].map(([label, icon]) => (
            <button
              type="button"
              key={label}
              className={`nav-item ${activePage === label ? "active" : ""}`}
              style={{
                width: "100%",
                border: 0,
                textAlign: "left",
                cursor: "pointer",
                font: "inherit",
              }}
              onClick={() => setActivePage(label)}
            >
              <span className="nav-icon">{icon}</span>
              {label}
            </button>
          ))}
        </nav>

        <div className="sidebar-divider" />
        <div className="nav-section-label">PREFERENCES</div>

        <button
          type="button"
          className={`nav-item ${activePage === "Settings" ? "active" : ""}`}
          style={{
            width: "100%",
            border: 0,
            textAlign: "left",
            cursor: "pointer",
            font: "inherit",
          }}
          onClick={() => setActivePage("Settings")}
        >
          <span className="nav-icon">⚙</span>
          Settings
        </button>

        <div className="sidebar-user">
          <div className="user-avatar">AI</div>
          <div>
            <strong>{currentUser?.full_name || name || "Developer"}</strong>
            <small>Personal workspace</small>
          </div>
          <button
            className="user-more"
            onClick={handleLogout}
            title="Logout"
          >
            ↪
          </button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> {activePage}
          </div>

          <div className="top-actions">
            <div className="system-status">
              <i />
              {loading ? "Reviewing code" : "System ready"}
            </div>

            <button className="help-button" aria-label="Help">?</button>

            <div className="top-avatar">
              {(name || "D").charAt(0).toUpperCase()}
            </div>

            <button
              className="help-button"
              onClick={handleLogout}
              title="Logout"
            >
              ↪
            </button>
          </div>
        </header>

        <div className="content">
          {activePage === "Overview" ? (
            <>
              <section className="hero">
                <div className="hero-copy">
                  <div className="eyebrow">
                    ✦ AI-POWERED DEVELOPMENT
                  </div>

                  <h1>
                    Code Review <span>Workspace.</span>
                  </h1>

                  <p>
                    Write better code. Find issues faster. Ship with confidence.
                  </p>

                  <div className="hero-tags">
                    <span>✦ Intelligent Analysis</span>
                    <span>◈ Code Security</span>
                  </div>
                </div>

                <div className="hero-brand">
                  <div className="mascot-scene">
                    <div className="cute-ghost">
                      <div className="ghost-halo" />

                      <div className="ghost-character">
                        <div className="ghost-shine" />

                        <div className="ghost-face">
                          <span className="ghost-eye eye-left" />
                          <span className="ghost-eye eye-right" />
                          <span className="ghost-blush blush-left" />
                          <span className="ghost-blush blush-right" />
                          <span className="ghost-mouth" />
                        </div>

                        <div className="ghost-arm arm-left" />
                        <div className="ghost-arm arm-right" />
                      </div>

                      <div className="ghost-shadow" />
                    </div>

                    <div className="mini-ghost mini-one"><span>•</span></div>
                    <div className="mini-ghost mini-two"><span>•</span></div>
                    <span className="magic-star star-one">✦</span>
                    <span className="magic-star star-two">✧</span>
                    <span className="magic-star star-three">✦</span>
                    <span className="magic-star star-four">✧</span>
                  </div>

                  <div className="hero-brand-name">
                    Revora <span>AI</span>
                  </div>

                  <div className="hero-brand-glow" />
                </div>
              </section>

              <section className="stats">
                <div className="stat-card">
                  <div className="stat-icon purple">⌘</div>
                  <div className="stat-label">Total Reviews</div>
                  <div className="stat-value">{reviewCount}</div>
                  <div className="stat-note">Code reviews completed</div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon blue">⚑</div>
                  <div className="stat-label">Issues Found</div>
                  <div className="stat-value">--</div>
                  <div className="stat-note">Detected in your code</div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon orange">◇</div>
                  <div className="stat-label">Security Alerts</div>
                  <div className="stat-value">--</div>
                  <div className="stat-note">Potential security risks</div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon green">✧</div>
                  <div className="stat-label">Code Quality</div>
                  <div className="stat-value">--</div>
                  <div className="stat-note">Quality score</div>
                </div>
              </section>

              <section className="review-section">
                <div className="section-heading">
                  <div>
                    <div className="section-eyebrow">YOUR WORKSPACE</div>
                    <h2>Start a Code Review</h2>
                    <p>
                      Paste your code below and let Revora AI analyze it.
                    </p>
                  </div>

                  <div className="language-tag">
                    <span className="python-dot">●</span>
                    Python
                  </div>
                </div>

                <div className="editor-card">
                  <div className="editor-toolbar">
                    <div className="editor-file">
                      <span>▤</span>
                      main.py
                    </div>
                    <span className="editor-language">PYTHON</span>
                  </div>

                  <div className="editor-body">
                    <div className="line-numbers">
                      {code.split("\n").map((_, index) => (
                        <div key={index}>{index + 1}</div>
                      ))}
                    </div>

                    <textarea
                      className="code-editor"
                      value={code}
                      onChange={(event) => {
                        setCode(event.target.value);
                        setReviewed(false);
                        setReview(null);
                        setError("");
                      }}
                      spellCheck={false}
                      aria-label="Python code editor"
                    />
                  </div>

                  <div className="editor-footer">
                    <span>
                      ● Python · {code.split("\n").length} lines
                    </span>

                    <button
                      className="review-button"
                      onClick={handleReview}
                      disabled={!code.trim() || loading}
                    >
                      {loading ? "Reviewing..." : "✦ Review My Code"}
                      <span>{loading ? "..." : "→"}</span>
                    </button>
                  </div>
                </div>
              </section>

              {/* AI REVIEW RESULTS */}
              <section className="results-card">
                <div className="results-heading">
                  <div>
                    <div className="section-eyebrow">AI ANALYSIS</div>
                    <h2>Review Results</h2>
                  </div>

                  <span className={`result-status ${reviewed ? "demo" : ""}`}>
                    {loading
                      ? "Analyzing"
                      : reviewed
                      ? "Review completed"
                      : error
                      ? "Review failed"
                      : "Waiting for review"}
                  </span>
                </div>

                {loading ? (
                  <div className="empty-results">
                    <div className="empty-icon">✧</div>
                    <h3>Revora is reviewing your code...</h3>
                    <p>
                      Please wait while your code is being analyzed.
                    </p>
                  </div>
                ) : error ? (
                  <div className="demo-results">
                    <div className="demo-icon">⚠</div>
                    <div>
                      <h3>Unable to complete review</h3>
                      <p>{error}</p>
                    </div>
                  </div>
                ) : reviewed && review ? (
                  <div className="review-results-content">
                    <div className="review-welcome">
                      <div className="demo-icon">✦</div>

                      <div>
                        <h3>
                          Hey! I found {review.findings.length}{" "}
                          {review.findings.length === 1 ? "issue" : "issues"}{" "}
                          in your code.
                        </h3>

                        <p>
                          I've checked your code. Here is what needs attention
                          and how we can fix it.
                        </p>

                        {review.summary && (
                          <p className="review-summary">{review.summary}</p>
                        )}
                      </div>
                    </div>

                    {review.findings.length > 0 ? (
                      <div className="finding-list">
                        {review.findings.map((finding, index) => {
                          const severity = (
                            finding.severity || "unknown"
                          ).toLowerCase();

                          return (
                            <article
                              className="finding-card"
                              key={`${index}-${finding.line_number ?? "unknown"}`}
                            >
                              <div className="finding-card-heading">
                                <h3>
                                  {index + 1}.{" "}
                                  {finding.title || "Code issue detected"}
                                </h3>

                                <span
                                  className={`severity-badge ${severity}`}
                                >
                                  {finding.severity || "Unknown severity"}
                                </span>
                              </div>

                              <div className="finding-meta">
                                {finding.category && (
                                  <span>{finding.category}</span>
                                )}

                                <span>
                                  Line {finding.line_number ?? "Not specified"}
                                </span>
                              </div>

                              <div className="finding-explanation">
                                <h4>What's wrong?</h4>
                                <p>
                                  {finding.description ||
                                    "No additional description was provided."}
                                </p>
                              </div>

                              <div className="finding-suggestion">
                                <h4>How can we fix it?</h4>
                                <p>
                                  {finding.suggestion ||
                                    "Review this part of the code and apply the recommended correction."}
                                </p>
                              </div>
                            </article>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="no-findings">
                        <h3>Great job! No issues were found.</h3>
                        <p>
                          Revora AI didn't detect any problems in this code
                          review.
                        </p>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="empty-results">
                    <div className="empty-icon">✧</div>
                    <h3>Your review results will appear here</h3>
                    <p>
                      Submit your code to see analysis, suggestions, and
                      potential issues.
                    </p>
                  </div>
                )}
              </section>
            </>
          ) : (
            <section className="review-section">
              <div className="section-heading">
                <div>
                  <div className="section-eyebrow">REVORA AI WORKSPACE</div>
                  <h2>{activePage}</h2>

                  <p>
                    {activePage === "Settings"
                      ? "Manage your account and workspace preferences."
                      : activePage === "Repositories"
                      ? "Your connected GitHub repositories will appear here."
                      : activePage === "Review History"
                      ? "Your completed code reviews will appear here."
                      : "Start and manage your code reviews here."}
                  </p>
                </div>
              </div>

              {activePage === "Settings" ? (
                <div className="results-card">
                  <div className="results-heading">
                    <h2>Account Settings</h2>
                  </div>

                  <p>
                    <strong>Name:</strong>{" "}
                    {currentUser?.full_name || name || "Developer"}
                  </p>

                  <p>
                    <strong>Email:</strong>{" "}
                    {currentUser?.email || "Not available"}
                  </p>

                  <p>
                    <strong>Workspace:</strong> Personal workspace
                  </p>

                  <button className="review-button" onClick={handleLogout}>
                    Log out <span>→</span>
                  </button>
                </div>
              ) : (
                <div className="results-card">
                  <div className="empty-results">
                    <div className="empty-icon">✧</div>

                    <h3>
                      {activePage === "Code Reviews"
                        ? "Ready to review code?"
                        : activePage === "Repositories"
                        ? "No repositories displayed yet"
                        : "No review history displayed yet"}
                    </h3>

                    <p>
                      {activePage === "Code Reviews"
                        ? "Choose Overview to submit code for an AI review."
                        : activePage === "Repositories"
                        ? "GitHub repository listing will be connected in the next step."
                        : "Completed review history will be connected in the next step."}
                    </p>

                    <button
                      className="review-button"
                      onClick={() => setActivePage("Overview")}
                    >
                      Go to Overview <span>→</span>
                    </button>
                  </div>
                </div>
              )}
            </section>
          )}

          <footer>
            <span>© 2026 Revora AI</span>
            <span>Review Smarter. Build Safer. ✦</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;