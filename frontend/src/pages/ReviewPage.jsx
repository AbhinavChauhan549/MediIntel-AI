
import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import API from "../services/api";
import "./ReviewPage.css";

function ReviewPage() {
    const { documentId } = useParams();
    const navigate = useNavigate();

    const [observations, setObservations] = useState([]);
    const [mentions, setMentions] = useState([]);
    const [pdfUrl, setPdfUrl] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    // Load document review data
    const loadReviewData = async () => {
        try {
            setLoading(true);
            setError("");

            const [
                observationsResponse,
                mentionsResponse,
                pdfResponse
            ] = await Promise.all([
                API.get(
                    `/api/documents/${documentId}/pending-observations`
                ),
                API.get(
                    `/api/documents/${documentId}/pending-mentions`
                ),
                API.get(
                    `/api/documents/${documentId}/file`,
                    { responseType: "blob" }
                )
            ]);

            setObservations(observationsResponse.data);
            setMentions(mentionsResponse.data);

            const blobUrl = URL.createObjectURL(pdfResponse.data);

            setPdfUrl(oldUrl => {
                if (oldUrl) URL.revokeObjectURL(oldUrl);
                return blobUrl;
            });

        } catch (err) {
            console.error(err);

            setError(
                err.response?.data?.detail ||
                "Unable to load document review data"
            );
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadReviewData();

        return () => {
            setPdfUrl(oldUrl => {
                if (oldUrl) URL.revokeObjectURL(oldUrl);
                return null;
            });
        };
    }, [documentId]);

    // Approve or reject observation
    const reviewObservation = async (observationId, action) => {
        try {
            await API.put(
                `/api/documents/observations/${observationId}/review`,
                {
                    action,
                    reviewer_comment: "Reviewed through MediIntel AI."
                }
            );

            setObservations(prev =>
                prev.filter(item => item.id !== observationId)
            );

        } catch (err) {
            alert(
                err.response?.data?.detail ||
                "Unable to update observation"
            );
        }
    };

    // Approve or reject mention
    const reviewMention = async (mentionId, action) => {
        try {
            await API.put(
                `/api/documents/mentions/${mentionId}/review`,
                {
                    action,
                    reviewer_comment: "Reviewed through MediIntel AI."
                }
            );

            setMentions(prev =>
                prev.filter(item => item.id !== mentionId)
            );

        } catch (err) {
            alert(
                err.response?.data?.detail ||
                "Unable to update clinical mention"
            );
        }
    };

    // Edit laboratory observation
    const editObservation = async (item) => {
        const newValue = window.prompt(
            `Enter corrected value for ${item.test_name}:`,
            item.value_text
        );

        if (newValue === null) return;

        if (!newValue.trim()) {
            alert("Value cannot be empty");
            return;
        }

        try {
            await API.put(
                `/api/documents/observations/${item.id}/review`,
                {
                    action: "edit",
                    test_name: item.test_name,
                    value_text: newValue.trim(),
                    unit: item.unit,
                    reference_range: item.reference_range,
                    reviewer_comment: "Value edited through MediIntel AI."
                }
            );

            setObservations(prev =>
                prev.filter(obs => obs.id !== item.id)
            );

        } catch (err) {
            alert(
                err.response?.data?.detail ||
                "Unable to edit observation"
            );
        }
    };

    if (loading) {
        return (
            <div className="review-message">
                Loading document review...
            </div>
        );
    }

    if (error) {
        return (
            <div className="review-message error">
                {error}
            </div>
        );
    }

    return (
        <div className="review-page">

            <div className="review-header">

                <div>
                    <h1>Clinical Review</h1>

                    <p>
                        Document ID: {documentId}
                    </p>
                </div>

                <div className="review-header-actions">

                    {/* NEW: Navigate to MediIntel AI Chat */}
                    <button
                        type="button"
                        className="chat-btn"
                        onClick={() => navigate(`/chat/${documentId}`)}
                    >
                        Ask MediIntel AI
                    </button>

                    <button
                        type="button"
                        className="refresh-btn"
                        onClick={loadReviewData}
                    >
                        Refresh
                    </button>

                </div>

            </div>

            <div className="review-layout">

                {/* PDF VIEWER */}
                <section className="pdf-section">

                    <h2>Original Document</h2>

                    {pdfUrl && (
                        <iframe
                            src={pdfUrl}
                            title="Original medical document"
                            className="pdf-viewer"
                        />
                    )}

                </section>

                {/* CLINICAL REVIEW */}
                <section className="clinical-section">

                    <h2>Laboratory Observations</h2>

                    {observations.length === 0 ? (

                        <p className="empty-message">
                            No pending laboratory observations.
                        </p>

                    ) : (

                        observations.map(item => (

                            <div
                                className="review-card"
                                key={item.id}
                            >

                                <div className="card-heading">

                                    <h3>{item.test_name}</h3>

                                    <span className="pending-badge">
                                        Pending
                                    </span>

                                </div>

                                <p>
                                    <strong>Value:</strong>{" "}
                                    {item.value_text}
                                </p>

                                <p>
                                    <strong>Unit:</strong>{" "}
                                    {item.unit || "Not available"}
                                </p>

                                <p>
                                    <strong>Reference range:</strong>{" "}
                                    {item.reference_range || "Not available"}
                                </p>

                                <p className="source-text">
                                    <strong>Source:</strong>{" "}
                                    {item.source_text}
                                </p>

                                <p className="page-number">
                                    Source page: {item.document_page_id}
                                </p>

                                <div className="review-actions">

                                    <button
                                        className="approve-btn"
                                        onClick={() =>
                                            reviewObservation(item.id, "approve")
                                        }
                                    >
                                        Approve
                                    </button>

                                    <button
                                        className="edit-btn"
                                        onClick={() => editObservation(item)}
                                    >
                                        Edit
                                    </button>

                                    <button
                                        className="reject-btn"
                                        onClick={() =>
                                            reviewObservation(item.id, "reject")
                                        }
                                    >
                                        Reject
                                    </button>

                                </div>

                            </div>

                        ))

                    )}

                    <h2 className="mentions-heading">
                        Medication and Diagnosis Mentions
                    </h2>

                    {mentions.length === 0 ? (

                        <p className="empty-message">
                            No pending clinical mentions.
                        </p>

                    ) : (

                        mentions.map(item => (

                            <div
                                className="review-card"
                                key={item.id}
                            >

                                <div className="card-heading">

                                    <h3>{item.entity_text}</h3>

                                    <span className="pending-badge">
                                        Pending
                                    </span>

                                </div>

                                <p>
                                    <strong>Type:</strong>{" "}
                                    {item.entity_type}
                                </p>

                                <p className="source-text">
                                    {item.context}
                                </p>

                                <div className="review-actions">

                                    <button
                                        className="approve-btn"
                                        onClick={() =>
                                            reviewMention(item.id, "approve")
                                        }
                                    >
                                        Approve
                                    </button>

                                    <button
                                        className="reject-btn"
                                        onClick={() =>
                                            reviewMention(item.id, "reject")
                                        }
                                    >
                                        Reject
                                    </button>

                                </div>

                            </div>

                        ))

                    )}

                </section>

            </div>

        </div>
    );
}

export default ReviewPage;
