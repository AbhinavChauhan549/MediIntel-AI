
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../services/api";
import "./Dashboard.css";

function Dashboard() {
    const navigate = useNavigate();
    const fileInputRef = useRef(null);

    // Document states
    const [documents, setDocuments] = useState([]);
    const [loading, setLoading] = useState(true);
    const [uploading, setUploading] = useState(false);
    const [processingId, setProcessingId] = useState(null);
    const [deletingId, setDeletingId] = useState(null);

    // Account deletion states
    const [deleteAccountOpen, setDeleteAccountOpen] = useState(false);
    const [deletePassword, setDeletePassword] = useState("");
    const [deleteConfirmation, setDeleteConfirmation] = useState("");
    const [deletingAccount, setDeletingAccount] = useState(false);

    // Upload form states
    const [patientId, setPatientId] = useState("");
    const [reportDate, setReportDate] = useState("");
    const [conditionName, setConditionName] = useState("");

    // Message states
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    // Fetch documents
    const fetchDocuments = async () => {
        try {
            setError("");

            const response = await API.get("/api/documents/");
            setDocuments(response.data);

        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Unable to load your documents."
            );
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchDocuments();
    }, []);

    // Upload document
    const handleUpload = async (event) => {
        const file = event.target.files?.[0];

        if (!file) return;

        setError("");
        setSuccess("");

        const allowedTypes = [
            "application/pdf",
            "image/jpeg",
            "image/png",
            "image/webp"
        ];

        if (!allowedTypes.includes(file.type)) {
            setError(
                "Only PDF, JPG, PNG and WEBP files are supported."
            );
            event.target.value = "";
            return;
        }

        if (file.size > 10 * 1024 * 1024) {
            setError("File size cannot exceed 10 MB.");
            event.target.value = "";
            return;
        }

        // Validate upload metadata
        if (!reportDate) {
            setError("Please select the medical report date.");
            event.target.value = "";
            return;
        }

        if (!conditionName.trim()) {
            setError("Please enter the medical condition.");
            event.target.value = "";
            return;
        }

        const formData = new FormData();

        formData.append("file", file);

        if (patientId.trim()) {
            formData.append("patient_id", patientId);
        }

        formData.append("report_date", reportDate);
        formData.append("condition_name", conditionName.trim());

        setUploading(true);

        try {
            await API.post(
                "/api/documents/upload",
                formData
            );

            setSuccess("Document uploaded successfully.");

            // Reset upload metadata
            setPatientId("");
            setReportDate("");
            setConditionName("");

            await fetchDocuments();

        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Document upload failed."
            );
        } finally {
            setUploading(false);
            event.target.value = "";
        }
    };

    // Process document
    const handleProcessing = async (documentId) => {
        setProcessingId(documentId);
        setError("");
        setSuccess("");

        try {
            // Step 1: Extract pages and text
            await API.post(
                `/api/documents/${documentId}/process`
            );

            // Step 2: Classify document
            await API.post(
                `/api/documents/${documentId}/classify`
            );

            // Step 3: Extract clinical observations and mentions
            await API.post(
                `/api/documents/${documentId}/extract-clinical-data`
            );

            // Step 4: Index document for RAG
            await API.post(
                `/api/documents/${documentId}/index`
            );

            setSuccess(
                "Document analysis completed successfully."
            );

            await fetchDocuments();

        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Document analysis failed. Please check the document status."
            );

            await fetchDocuments();

        } finally {
            setProcessingId(null);
        }
    };

    // Delete document
    const handleDelete = async (documentId, filename) => {
        const confirmed = window.confirm(
            `Are you sure you want to permanently delete "${filename}"?\n\n` +
            "This will also delete its extracted clinical data, review history, " +
            "and indexed search data. This action cannot be undone."
        );

        if (!confirmed) return;

        setDeletingId(documentId);
        setError("");
        setSuccess("");

        try {
            await API.delete(`/api/documents/${documentId}`);

            // Immediately remove the deleted document from the UI.
            setDocuments((previousDocuments) =>
                previousDocuments.filter(
                    (doc) => doc.id !== documentId
                )
            );

            setSuccess(
                "Document and its associated data deleted successfully."
            );

        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Unable to delete the document. Please try again."
            );
        } finally {
            setDeletingId(null);
        }
    };

    // Logout
    const handleLogout = () => {
        localStorage.removeItem("access_token");
        navigate("/login");
    };

    // Delete account permanently
    const handleDeleteAccount = async (event) => {
        event.preventDefault();

        if (deleteConfirmation !== "DELETE") {
            setError(
                'Please type DELETE to confirm account deletion.'
            );
            return;
        }

        if (!deletePassword.trim()) {
            setError("Please enter your current password.");
            return;
        }

        setDeletingAccount(true);
        setError("");
        setSuccess("");

        try {
            await API.delete("/api/auth/account", {
                data: {
                    password: deletePassword
                }
            });

            // Clear authentication after successful deletion
            localStorage.removeItem("access_token");

            navigate("/login", { replace: true });

        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Account deletion failed. Please try again."
            );

            setDeletingAccount(false);
        }
    };

    // Format file size
    const formatFileSize = (bytes) => {
        if (bytes < 1024) return `${bytes} B`;

        if (bytes < 1024 * 1024) {
            return `${(bytes / 1024).toFixed(1)} KB`;
        }

        return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
    };

    // Format date
    const formatDate = (dateValue) => {
        if (!dateValue) return "Not available";

        return new Date(dateValue).toLocaleDateString();
    };

    // Dashboard statistics
    const processedCount = documents.filter(
        (doc) => doc.status === "processed"
    ).length;

    const pendingCount = documents.filter(
        (doc) => doc.status !== "processed"
    ).length;

    return (
        <div className="dashboard">

            {/* Header */}
            <header className="dashboard-header">

                <div className="dashboard-brand">
                    <h2>MediIntel AI</h2>
                    <span>Healthcare Document Intelligence</span>
                </div>

                <nav className="dashboard-nav">

                    <button
                        className="nav-active"
                        onClick={() => navigate("/dashboard")}
                    >
                        Dashboard
                    </button>

                    <button onClick={() => navigate("/research")}>
                        Clinical Research
                    </button>

                    {/* Health Progress navigation */}
                    <button onClick={() => navigate("/health-progress")}>
                        Health Progress
                    </button>

                    {/* Delete Account */}
                    <button
                        className="delete-account-nav-button"
                        onClick={() => {
                            setError("");
                            setSuccess("");
                            setDeletePassword("");
                            setDeleteConfirmation("");
                            setDeleteAccountOpen(true);
                        }}
                    >
                        Delete Account
                    </button>

                    <button onClick={handleLogout}>
                        Logout
                    </button>

                </nav>

            </header>

            <main className="dashboard-main">

                {/* Welcome section */}
                <section className="dashboard-welcome">

                    <div>
                        <p className="dashboard-eyebrow">
                            WORKSPACE
                        </p>

                        <h1>Document Dashboard</h1>

                        <p>
                            Upload, process and review your healthcare
                            documents from one place.
                        </p>
                    </div>

                </section>

                {/* Alerts */}
                {error && (
                    <div className="dashboard-alert error">
                        {error}
                    </div>
                )}

                {success && (
                    <div className="dashboard-alert success">
                        {success}
                    </div>
                )}

                {/* Account deletion confirmation dialog */}
                {deleteAccountOpen && (
                    <div className="delete-account-overlay">
                        <div
                            className="delete-account-modal"
                            role="dialog"
                            aria-modal="true"
                            aria-labelledby="delete-account-title"
                        >
                            <h2 id="delete-account-title">
                                Delete Your Account?
                            </h2>

                            <p>
                                This action is permanent. Your account,
                                uploaded medical documents, clinical data,
                                patient records, conversations, and associated
                                information will be deleted.
                            </p>

                            <form onSubmit={handleDeleteAccount}>

                                <label htmlFor="deletePassword">
                                    Current Password
                                </label>

                                <input
                                    id="deletePassword"
                                    type="password"
                                    value={deletePassword}
                                    onChange={(e) =>
                                        setDeletePassword(e.target.value)
                                    }
                                    placeholder="Enter your current password"
                                    autoComplete="current-password"
                                    required
                                    disabled={deletingAccount}
                                />

                                <label htmlFor="deleteConfirmation">
                                    Type DELETE to confirm
                                </label>

                                <input
                                    id="deleteConfirmation"
                                    type="text"
                                    value={deleteConfirmation}
                                    onChange={(e) =>
                                        setDeleteConfirmation(e.target.value)
                                    }
                                    placeholder="DELETE"
                                    required
                                    disabled={deletingAccount}
                                />

                                <div className="delete-account-modal-actions">

                                    <button
                                        type="button"
                                        onClick={() => {
                                            setDeleteAccountOpen(false);
                                            setDeletePassword("");
                                            setDeleteConfirmation("");
                                        }}
                                        disabled={deletingAccount}
                                    >
                                        Cancel
                                    </button>

                                    <button
                                        type="submit"
                                        disabled={
                                            deletingAccount ||
                                            deleteConfirmation !== "DELETE" ||
                                            !deletePassword.trim()
                                        }
                                    >
                                        {deletingAccount
                                            ? "Deleting Account..."
                                            : "Permanently Delete Account"}
                                    </button>

                                </div>

                            </form>
                        </div>
                    </div>
                )}

                {/* Upload section */}
                <section className="documents-section">

                    <div className="section-heading">
                        <div>
                            <h2>Upload Medical Report</h2>

                            <p>
                                Add report details to enable longitudinal
                                clinical comparison.
                            </p>
                        </div>
                    </div>

                    <div className="upload-form">

                        <div className="upload-field">

                            <label htmlFor="patientId">
                                Patient ID
                            </label>

                            <input
                                id="patientId"
                                type="number"
                                min="1"
                                placeholder="Enter patient ID"
                                value={patientId}
                                onChange={(e) =>
                                    setPatientId(e.target.value)
                                }
                            />

                            <small>
                                Enter the ID of an existing patient.
                                Leave empty if this report is not
                                associated with a patient yet.
                            </small>

                        </div>

                        <div className="upload-field">

                            <label htmlFor="reportDate">
                                Medical Report Date
                            </label>

                            <input
                                id="reportDate"
                                type="date"
                                value={reportDate}
                                max={new Date().toISOString().split("T")[0]}
                                onChange={(e) =>
                                    setReportDate(e.target.value)
                                }
                            />

                        </div>

                        <div className="upload-field">

                            <label htmlFor="conditionName">
                                Disease / Medical Condition
                            </label>

                            <input
                                id="conditionName"
                                type="text"
                                placeholder="e.g. Type 2 Diabetes Mellitus"
                                value={conditionName}
                                onChange={(e) =>
                                    setConditionName(e.target.value)
                                }
                            />

                        </div>

                        <div className="upload-actions">

                            <button
                                className="upload-button"
                                onClick={() =>
                                    fileInputRef.current?.click()
                                }
                                disabled={uploading}
                            >
                                {uploading
                                    ? "Uploading..."
                                    : "+ Select & Upload Report"}
                            </button>

                            <input
                                ref={fileInputRef}
                                type="file"
                                accept=".pdf,.jpg,.jpeg,.png,.webp"
                                hidden
                                onChange={handleUpload}
                            />

                        </div>

                    </div>

                </section>

                {/* Dashboard statistics */}
                <section className="dashboard-stats">

                    <div className="stat-card">
                        <span>Total Documents</span>
                        <strong>{documents.length}</strong>
                    </div>

                    <div className="stat-card">
                        <span>Processed Documents</span>
                        <strong>{processedCount}</strong>
                    </div>

                    <div className="stat-card">
                        <span>Pending Documents</span>
                        <strong>{pendingCount}</strong>
                    </div>

                </section>

                {/* Documents list */}
                <section className="documents-section">

                    <div className="section-heading">

                        <div>
                            <h2>Your Documents</h2>

                            <p>
                                Manage your uploaded medical records.
                            </p>
                        </div>

                        <button
                            className="refresh-button"
                            onClick={fetchDocuments}
                        >
                            Refresh
                        </button>

                    </div>

                    {loading ? (

                        <div className="empty-state">
                            Loading documents...
                        </div>

                    ) : documents.length === 0 ? (

                        <div className="empty-state">

                            <h3>No documents uploaded yet</h3>

                            <p>
                                Upload a medical report to start
                                using MediIntel AI.
                            </p>

                        </div>

                    ) : (

                        <div className="documents-list">

                            {documents.map((doc) => (

                                <article
                                    className="document-card"
                                    key={doc.id}
                                >

                                    <div className="document-info">

                                        <div className="document-icon">
                                            {doc.mime_type === "application/pdf"
                                                ? "PDF"
                                                : "IMG"}
                                        </div>

                                        <div className="document-details">

                                            <h3>
                                                {doc.original_filename}
                                            </h3>

                                            <p>
                                                ID: {doc.id} ·{" "}
                                                {formatFileSize(doc.file_size)}
                                                {" "}· Uploaded{" "}
                                                {formatDate(doc.uploaded_at)}
                                            </p>

                                            <p>
                                                Report Date:{" "}
                                                {formatDate(doc.report_date)}
                                            </p>

                                            <p>
                                                Patient ID:{" "}
                                                {doc.patient_id ?? "Not assigned"}
                                            </p>

                                            <p>
                                                Condition:{" "}
                                                {doc.condition_name || "Not specified"}
                                            </p>

                                            <p className="document-type">
                                                {doc.document_type || "Not classified"}
                                            </p>

                                        </div>

                                    </div>

                                    <div className="document-actions">

                                        <span
                                            className={`status status-${doc.status}`}
                                        >
                                            {doc.status}
                                        </span>

                                        {doc.status !== "processed" ? (

                                            <button
                                                className="process-button"
                                                disabled={
                                                    processingId !== null ||
                                                    deletingId !== null
                                                }
                                                onClick={() =>
                                                    handleProcessing(doc.id)
                                                }
                                            >
                                                {processingId === doc.id
                                                    ? "Analyzing..."
                                                    : "Analyze Document"}
                                            </button>

                                        ) : (

                                            <>

                                                <button
                                                    className="review-button"
                                                    onClick={() =>
                                                        navigate(`/review/${doc.id}`)
                                                    }
                                                    disabled={deletingId !== null}
                                                >
                                                    Review
                                                </button>

                                                <button
                                                    className="chat-button"
                                                    onClick={() =>
                                                        navigate(`/chat/${doc.id}`)
                                                    }
                                                    disabled={deletingId !== null}
                                                >
                                                    Chat
                                                </button>

                                            </>

                                        )}

                                        {/* Delete document */}
                                        <button
                                            className="delete-button"
                                            onClick={() =>
                                                handleDelete(
                                                    doc.id,
                                                    doc.original_filename
                                                )
                                            }
                                            disabled={
                                                deletingId !== null ||
                                                processingId === doc.id
                                            }
                                        >
                                            {deletingId === doc.id
                                                ? "Deleting..."
                                                : "Delete"}
                                        </button>

                                    </div>

                                </article>

                            ))}

                        </div>

                    )}

                </section>

            </main>

        </div>
    );
}

export default Dashboard;
