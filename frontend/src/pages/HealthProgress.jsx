
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";
import "./HealthProgress.css";
import ReactMarkdown from "react-markdown";

function HealthProgress() {
    const navigate = useNavigate();

    const [patients, setPatients] = useState([]);
    const [patientId, setPatientId] = useState("");
    const [condition, setCondition] = useState("");

    const [progress, setProgress] = useState(null);
    const [loadingPatients, setLoadingPatients] = useState(true);
    const [loadingProgress, setLoadingProgress] = useState(false);

    const [error, setError] = useState("");

    // Fetch patients belonging to the logged-in user.
    useEffect(() => {
        const fetchPatients = async () => {
            try {
                const response = await API.get("/api/patients/");
                setPatients(response.data || []);
            } catch (err) {
                setError(
                    err.response?.data?.detail ||
                    "Unable to load patients."
                );
            } finally {
                setLoadingPatients(false);
            }
        };

        fetchPatients();
    }, []);

    // Fetch clinical comparison and AI summary.
    const handleCompare = async (event) => {
        event.preventDefault();

        setError("");
        setProgress(null);

        if (!patientId) {
            setError("Please select a patient.");
            return;
        }

        if (!condition.trim()) {
            setError("Please enter a medical condition.");
            return;
        }

        setLoadingProgress(true);

        try {
            const response = await API.get(
                `/api/patients/${patientId}/clinical-progress/summary`,
                {
                    params: {
                        condition: condition.trim()
                    }
                }
            );

            setProgress(response.data);

        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Unable to generate clinical progress."
            );
        } finally {
            setLoadingProgress(false);
        }
    };

    const formatDate = (dateValue) => {
        if (!dateValue) return "Not available";

        return new Date(`${dateValue}T00:00:00`).toLocaleDateString(
            "en-IN",
            {
                day: "numeric",
                month: "short",
                year: "numeric"
            }
        );
    };

    const formatValue = (value) => {
        if (value === null || value === undefined) {
            return "Not available";
        }

        return value;
    };

    const formatCategory = (category) => {
        if (!category) return "Not available";

        return category
            .replaceAll("_", " ")
            .replace(/\b\w/g, (char) => char.toUpperCase());
    };

    const getTrendClass = (category) => {
        switch (category) {
            case "potentially_favorable":
                return "trend-favorable";

            case "potentially_unfavorable":
                return "trend-unfavorable";

            case "insufficient_data":
                return "trend-warning";

            default:
                return "trend-neutral";
        }
    };

    const comparison = progress?.comparison;
    const previousReport = comparison?.previous_report;
    const latestReport = comparison?.latest_report;
    const comparisons = comparison?.comparisons || [];

    return (
        <div className="health-progress">

            {/* Header */}
            <header className="health-header">

                <div>
                    <h2>MediIntel AI</h2>
                    <span>Healthcare Document Intelligence</span>
                </div>

                <nav>
                    <button onClick={() => navigate("/dashboard")}>
                        Dashboard
                    </button>

                    <button onClick={() => navigate("/research")}>
                        Clinical Research
                    </button>

                    <button className="health-nav-active">
                        Health Progress
                    </button>
                </nav>

            </header>

            <main className="health-main">

                {/* Page introduction */}
                <section className="health-intro">
                    <p className="health-eyebrow">
                        LONGITUDINAL HEALTH ANALYSIS
                    </p>

                    <h1>Health Progress</h1>

                    <p>
                        Compare historical medical reports and understand
                        how your laboratory results have changed over time.
                    </p>
                </section>

                {/* Patient and condition selection */}
                <section className="health-panel">

                    <div className="health-section-heading">
                        <h2>Select Patient & Condition</h2>

                        <p>
                            Choose a patient and the condition for which
                            you want to compare medical reports.
                        </p>
                    </div>

                    <form
                        className="health-form"
                        onSubmit={handleCompare}
                    >

                        <div className="health-field">

                            <label htmlFor="health-patient">
                                Patient
                            </label>

                            <select
                                id="health-patient"
                                value={patientId}
                                onChange={(e) => {
                                    setPatientId(e.target.value);
                                    setProgress(null);
                                    setError("");
                                }}
                                disabled={loadingPatients}
                            >
                                <option value="">
                                    {loadingPatients
                                        ? "Loading patients..."
                                        : "Select a patient"}
                                </option>

                                {patients.map((patient) => (
                                    <option
                                        key={patient.id}
                                        value={patient.id}
                                    >
                                        {patient.full_name} — {patient.patient_code}
                                    </option>
                                ))}
                            </select>

                        </div>

                        <div className="health-field">

                            <label htmlFor="health-condition">
                                Medical Condition
                            </label>

                            <input
                                id="health-condition"
                                type="text"
                                placeholder="e.g. General Health"
                                value={condition}
                                onChange={(e) => {
                                    setCondition(e.target.value);
                                    setProgress(null);
                                    setError("");
                                }}
                            />

                        </div>

                        <button
                            className="health-compare-button"
                            type="submit"
                            disabled={loadingProgress || loadingPatients}
                        >
                            {loadingProgress
                                ? "Analyzing Reports..."
                                : "Compare Reports"}
                        </button>

                    </form>

                    {patients.length === 0 && !loadingPatients && (
                        <p className="health-muted">
                            No patients found. Create a patient before
                            using Health Progress.
                        </p>
                    )}

                </section>

                {/* Error */}
                {error && (
                    <div className="health-alert health-error">
                        {error}
                    </div>
                )}

                {/* Loading */}
                {loadingProgress && (
                    <div className="health-loading">
                        Comparing reports and generating AI summary...
                    </div>
                )}

                {/* Results */}
                {progress && (
                    <>

                        {/* Report overview */}
                        <section className="health-report-grid">

                            <article className="health-report-card">

                                <span>Previous Report</span>

                                <h3>
                                    {formatDate(previousReport?.report_date)}
                                </h3>

                                <p>
                                    Document ID:{" "}
                                    {previousReport?.document_id ?? "N/A"}
                                </p>

                            </article>

                            <article className="health-report-card latest">

                                <span>Latest Report</span>

                                <h3>
                                    {formatDate(latestReport?.report_date)}
                                </h3>

                                <p>
                                    Document ID:{" "}
                                    {latestReport?.document_id ?? "N/A"}
                                </p>

                            </article>

                        </section>

                        {/* Observation counts */}
                        <section className="health-stats">

                            <article>
                                <span>Tests Compared</span>
                                <strong>{comparisons.length}</strong>
                            </article>

                            <article>
                                <span>Previous Approved Observations</span>
                                <strong>
                                    {comparison?.approved_observations?.previous ?? 0}
                                </strong>
                            </article>

                            <article>
                                <span>Latest Approved Observations</span>
                                <strong>
                                    {comparison?.approved_observations?.latest ?? 0}
                                </strong>
                            </article>

                        </section>

                        {/* Comparison table */}
                        <section className="health-panel">

                            <div className="health-section-heading">
                                <h2>Clinical Report Comparison</h2>

                                <p>
                                    Previous report compared with the latest
                                    available report.
                                </p>
                            </div>

                            {comparisons.length > 0 ? (

                                <div className="health-table-wrapper">

                                    <table className="health-table">

                                        <thead>
                                            <tr>
                                                <th>Test</th>
                                                <th>Previous</th>
                                                <th>Latest</th>
                                                <th>Difference</th>
                                                <th>Direction</th>
                                                <th>Clinical Trend</th>
                                            </tr>
                                        </thead>

                                        <tbody>

                                            {comparisons.map((item, index) => (

                                                <tr key={`${item.test_name}-${index}`}>

                                                    <td>
                                                        <strong>
                                                            {item.test_name}
                                                        </strong>
                                                    </td>

                                                    <td>
                                                        {formatValue(item.previous_value)}
                                                        {" "}
                                                        {item.unit}
                                                    </td>

                                                    <td>
                                                        {formatValue(item.latest_value)}
                                                        {" "}
                                                        {item.unit}
                                                    </td>

                                                    <td>
                                                        {formatValue(item.difference)}
                                                        {" "}
                                                        {item.unit}
                                                    </td>

                                                    <td>
                                                        {formatCategory(item.direction)}
                                                    </td>

                                                    <td>
                                                        <span
                                                            className={`health-trend ${getTrendClass(
                                                                item.trend_interpretation?.category
                                                            )}`}
                                                        >
                                                            {formatCategory(
                                                                item.trend_interpretation?.category
                                                            )}
                                                        </span>
                                                    </td>

                                                </tr>

                                            ))}

                                        </tbody>

                                    </table>

                                </div>

                            ) : (
                                <p className="health-muted">
                                    No comparable clinical observations found.
                                </p>
                            )}

                        </section>

                        {/* Reference range warning */}
                        {comparisons.some(
                            (item) =>
                                item.trend_interpretation?.category ===
                                "insufficient_data"
                        ) && (
                                <div className="health-alert health-warning">
                                    Some clinical trends cannot be interpreted
                                    because reference-range information is
                                    missing or unavailable. Numerical changes
                                    alone do not establish improvement or
                                    deterioration.
                                </div>
                            )}

                        {/* Unmatched and ambiguous tests */}
                        {(comparison?.unmatched_tests?.length > 0 ||
                            comparison?.ambiguous_tests?.length > 0) && (

                                <section className="health-panel">

                                    <h2>Tests Requiring Review</h2>

                                    {comparison.unmatched_tests?.length > 0 && (
                                        <p>
                                            <strong>Unmatched tests:</strong>{" "}
                                            {comparison.unmatched_tests.join(", ")}
                                        </p>
                                    )}

                                    {comparison.ambiguous_tests?.length > 0 && (
                                        <p>
                                            <strong>Ambiguous tests:</strong>{" "}
                                            {comparison.ambiguous_tests.join(", ")}
                                        </p>
                                    )}

                                </section>
                            )}

                        {/* AI Summary */}
                        <section className="health-ai-panel">

                            <div className="health-ai-heading">
                                <span>MEDIINTEL AI</span>
                                <h2>AI-Generated Progress Summary</h2>
                            </div>

                            {progress.ai_summary ? (
                                <div className="health-ai-content">
                                    <ReactMarkdown>
                                        {progress.ai_summary || "No AI summary available."}
                                    </ReactMarkdown>
                                </div>
                            ) : (
                                <p>
                                    {progress.message ||
                                        "AI summary is not available."}
                                </p>
                            )}

                        </section>

                        <p className="health-disclaimer">
                            MediIntel provides informational assistance
                            based on extracted medical records. This
                            comparison is not a diagnosis or a substitute
                            for professional medical advice.
                        </p>

                    </>
                )}

            </main>

        </div>
    );
}

export default HealthProgress;
