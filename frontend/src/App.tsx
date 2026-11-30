
import { useState } from "react";
import {
  Code2,
  ShieldCheck,
  Bug,
  Zap,
  Search,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Sparkles,
  ShieldAlert,
  Copy,
} from "lucide-react";
import "./App.css";

type Finding = {
  title: string;
  severity: string;
  category: string;
  issue: string;
  explanation: string;
  suggested_fix: string;
};

type ReviewResult = {
  summary: string;
  overall_risk: string;
  findings: Finding[];
  security: {
    status: string;
    details: string;
  };
  performance: {
    status: string;
    details: string;
  };
  corrected_code: string;
};

function App() {
  const [code, setCode] = useState("");
  const [language, setLanguage] = useState("python");
  const [review, setReview] = useState<ReviewResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleReview = async () => {
    if (!code.trim()) {
      setError("Please enter some code before starting the review.");
      return;
    }

    setLoading(true);
    setError("");
    setReview(null);

    try {
      const response = await fetch("http://localhost:5000/review", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          code,
          language,
        }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.message || result.detail || "Review failed"
        );
      }

      if (!result.review || typeof result.review !== "object") {
        throw new Error("The AI service returned an invalid review format.");
      }

      setReview(result.review as ReviewResult);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the backend."
      );
    } finally {
      setLoading(false);
    }
  };

  const copyCode = async () => {
    if (review?.corrected_code) {
      try {
        await navigator.clipboard.writeText(review.corrected_code);
      } catch {
        setError("Unable to copy code. Please copy it manually.");
      }
    }
  };

  const getSeverityClass = (severity: string) => {
    switch (severity?.toLowerCase()) {
      case "critical":
        return "severity-critical";
      case "high":
        return "severity-high";
      case "medium":
        return "severity-medium";
      default:
        return "severity-low";
    }
  };

  const getRiskClass = (risk: string) => {
    switch (risk?.toLowerCase()) {
      case "critical":
        return "severity-critical";
      case "high":
        return "severity-high";
      case "medium":
        return "severity-medium";
      default:
        return "severity-low";
    }
  };

  const findings = Array.isArray(review?.findings)
    ? review.findings
    : [];

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Code2 size={25} />
          </div>
          <div>
            <h2>CodeGuard</h2>
            <span>AI REVIEW AGENT</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="section-label">WORKSPACE</p>

          <div className="nav-item active">
            <Code2 size={19} />
            <span>Code Review</span>
          </div>

          <div className="nav-item">
            <ShieldCheck size={19} />
            <span>Security Analysis</span>
          </div>

          <div className="nav-item">
            <Bug size={19} />
            <span>Bug Detection</span>
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="status-dot" />
          <span>AI Engine Connected</span>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="breadcrumb">WORKSPACE / CODE REVIEW</p>
            <h1>AI Code Review Agent</h1>
          </div>

          <div className="engine-status">
            <span className="status-dot" />
            Claude AI
          </div>
        </header>

        <section className="welcome">
          <div>
            <div className="welcome-label">
              <Sparkles size={15} />
              INTELLIGENT CODE ANALYSIS
            </div>

            <h2>Write better code. Find bugs faster.</h2>

            <p>
              Analyze your code with AI to identify bugs, security
              vulnerabilities and performance issues.
            </p>
          </div>

          <div className="welcome-icon">
            <Code2 size={55} />
          </div>
        </section>

        <section className="stats">
          <div className="stat-card">
            <div className="stat-icon purple">
              <Search size={21} />
            </div>
            <div>
              <h3>AI Powered</h3>
              <p>Code Analysis</p>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon red">
              <Bug size={21} />
            </div>
            <div>
              <h3>Bug Detection</h3>
              <p>Logic & Runtime Issues</p>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon green">
              <ShieldCheck size={21} />
            </div>
            <div>
              <h3>Security</h3>
              <p>Vulnerability Checks</p>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon orange">
              <Zap size={21} />
            </div>
            <div>
              <h3>Optimization</h3>
              <p>Performance Suggestions</p>
            </div>
          </div>
        </section>

        <section className="workspace">
          <div className="editor-panel">
            <div className="panel-header">
              <div>
                <h3>Code Editor</h3>
                <p>Paste your source code below</p>
              </div>

              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
              >
                <option value="python">Python</option>
                <option value="javascript">JavaScript</option>
                <option value="typescript">TypeScript</option>
                <option value="java">Java</option>
                <option value="cpp">C++</option>
              </select>
            </div>

            <div className="editor">
              <div className="editor-toolbar">
                <span className="file-name">
                  <Code2 size={15} />
                  main.
                  {language === "python"
                    ? "py"
                    : language === "java"
                    ? "java"
                    : language === "cpp"
                    ? "cpp"
                    : language === "typescript"
                    ? "ts"
                    : "js"}
                </span>

                <span>Source Code</span>
              </div>

              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder={`# Paste your ${language} code here...\n\n# Example:\ndef divide(a, b):\n    return a / b\n\nprint(divide(10, 0))`}
                spellCheck={false}
              />
            </div>

            {error && (
              <div className="error-message">
                <AlertCircle size={17} />
                {error}
              </div>
            )}

            <button
              className="review-button"
              onClick={handleReview}
              disabled={loading}
            >
              {loading ? (
                <>
                  <Loader2 className="spin" size={19} />
                  Analyzing Code...
                </>
              ) : (
                <>
                  <Sparkles size={19} />
                  Review My Code
                </>
              )}
            </button>
          </div>

          <div className="result-panel">
            <div className="panel-header">
              <div>
                <h3>AI Review Results</h3>
                <p>Findings and suggested fixes</p>
              </div>

              <span className="ai-badge">AI POWERED</span>
            </div>

            <div className="result-content">
              {!review && !loading && (
                <div className="empty-state">
                  <div className="empty-icon">
                    <ShieldCheck size={42} />
                  </div>

                  <h3>Ready to Review</h3>

                  <p>
                    Your code review results will appear here.
                    Submit your code to get started.
                  </p>

                  <div className="feature-list">
                    <span>
                      <CheckCircle2 size={16} /> Bug detection
                    </span>
                    <span>
                      <CheckCircle2 size={16} /> Security analysis
                    </span>
                    <span>
                      <CheckCircle2 size={16} /> Performance suggestions
                    </span>
                    <span>
                      <CheckCircle2 size={16} /> Recommended fixes
                    </span>
                  </div>
                </div>
              )}

              {loading && (
                <div className="loading-state">
                  <Loader2 className="spin" size={38} />
                  <h3>Analyzing your code...</h3>
                  <p>Claude AI is reviewing your submission.</p>
                </div>
              )}

              {review && !loading && (
                <div className="review-output">
                  <div className="success-heading">
                    <CheckCircle2 size={19} />
                    Review completed
                  </div>

                  <div className="review-summary">
                    <h3>Review Summary</h3>
                    <p>{review.summary || "No summary provided."}</p>

                    <div className="risk-row">
                      <span>Overall Risk</span>
                      <span
                        className={`severity-badge ${getRiskClass(
                          review.overall_risk
                        )}`}
                      >
                        {review.overall_risk || "Unknown"}
                      </span>
                    </div>
                  </div>

                  <div className="finding-counts">
                    {["Critical", "High", "Medium", "Low"].map(
                      (severity) => (
                        <div
                          className="count-card"
                          key={severity}
                        >
                          <strong>
                            {
                              findings.filter(
                                (item) =>
                                  item.severity?.toLowerCase() ===
                                  severity.toLowerCase()
                              ).length
                            }
                          </strong>
                          <span>{severity}</span>
                        </div>
                      )
                    )}
                  </div>

                  <div className="review-section">
                    <h3>
                      <Bug size={19} />
                      Code Findings ({findings.length})
                    </h3>

                    {findings.length === 0 ? (
                      <p className="no-issues">
                        <CheckCircle2 size={17} />
                        No issues were reported by the AI review.
                      </p>
                    ) : (
                      findings.map((finding, index) => (
                        <div className="finding-card" key={index}>
                          <div className="finding-header">
                            <h4>
                              {index + 1}. {finding.title}
                            </h4>

                            <span
                              className={`severity-badge ${getSeverityClass(
                                finding.severity
                              )}`}
                            >
                              {finding.severity}
                            </span>
                          </div>

                          <span className="category-label">
                            {finding.category}
                          </span>

                          <div className="finding-detail">
                            <strong>Issue</strong>
                            <p>{finding.issue}</p>
                          </div>

                          <div className="finding-detail">
                            <strong>Explanation</strong>
                            <p>{finding.explanation}</p>
                          </div>

                          <div className="fix-detail">
                            <strong>Suggested Fix</strong>
                            <p>{finding.suggested_fix}</p>
                          </div>
                        </div>
                      ))
                    )}
                  </div>

                  <div className="review-section">
                    <h3>
                      <ShieldAlert size={19} />
                      Security Analysis
                    </h3>

                    <div className="analysis-card">
                      <strong>
                        {review.security?.status || "Not provided"}
                      </strong>
                      <p>
                        {review.security?.details ||
                          "No security details provided."}
                      </p>
                    </div>
                  </div>

                  <div className="review-section">
                    <h3>
                      <Zap size={19} />
                      Performance Analysis
                    </h3>

                    <div className="analysis-card">
                      <strong>
                        {review.performance?.status || "Not provided"}
                      </strong>
                      <p>
                        {review.performance?.details ||
                          "No performance details provided."}
                      </p>
                    </div>
                  </div>

                  <div className="review-section">
                    <div className="corrected-header">
                      <h3>
                        <Code2 size={19} />
                        Corrected Code
                      </h3>

                      <button
                        className="copy-button"
                        onClick={copyCode}
                        type="button"
                      >
                        <Copy size={15} />
                        Copy Code
                      </button>
                    </div>

                    <pre className="corrected-code">
                      {review.corrected_code ||
                        "No corrected code provided."}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        <footer>
          <span>CodeGuard AI · Intelligent Code Review</span>
          <span>Powered by React, FastAPI & Claude</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
