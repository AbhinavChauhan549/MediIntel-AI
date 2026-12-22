
import { useState, useEffect } from "react";
import API from "../services/api";
import "./ResearchPage.css";

function ResearchPage() {
    // =========================================
    // RESEARCH SEARCH STATES
    // =========================================

    const [query, setQuery] = useState("");
    const [articles, setArticles] = useState([]);
    const [activeFilter, setActiveFilter] = useState("All");

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [hasSearched, setHasSearched] = useState(false);

    const [expandedArticles, setExpandedArticles] = useState([]);

    // Provider availability
    const [providerStatus, setProviderStatus] = useState({
        PubMed: "idle",
        "Europe PMC": "idle"
    });

    // =========================================
    // SUMMARIZATION STATES
    // =========================================

    const [summarizingArticleId, setSummarizingArticleId] =
        useState(null);

    const [summaryData, setSummaryData] = useState(null);
    const [summaryError, setSummaryError] = useState("");

    // =========================================
    // PERSISTENT RESEARCH CHAT HISTORY
    // =========================================

    const [conversations, setConversations] = useState([]);
    const [currentConversationId, setCurrentConversationId] = useState(null);

    const [historyLoading, setHistoryLoading] = useState(false);
    const [conversationLoading, setConversationLoading] = useState(false);
    const [deletingConversationId, setDeletingConversationId] = useState(null);

    // =========================================
    // RESEARCH CHATBOT STATES
    // =========================================

    const [selectedChatArticle, setSelectedChatArticle] =
        useState(null);

    const [chatMessages, setChatMessages] = useState([]);
    const [chatQuestion, setChatQuestion] = useState("");

    const [chatLoading, setChatLoading] = useState(false);
    const [chatError, setChatError] = useState("");

    // =========================================
    // SEARCH RESEARCH ARTICLES
    // =========================================

    const searchResearch = async (e) => {
        e?.preventDefault?.();

        const searchQuery = query.trim();

        if (searchQuery.length < 2) {
            setError("Please enter at least 2 characters.");
            return;
        }

        try {
            setLoading(true);
            setError("");
            setHasSearched(true);

            setArticles([]);
            setExpandedArticles([]);
            setActiveFilter("All");

            setProviderStatus({
                PubMed: "loading",
                "Europe PMC": "loading"
            });

            const response = await API.get(
                "/api/research/search",
                {
                    params: {
                        query: searchQuery,
                        limit: 10
                    }
                }
            );

            const result = response.data;

            if (!result || !Array.isArray(result.articles)) {
                throw new Error("Invalid research API response.");
            }

            setArticles(result.articles);

            setProviderStatus({
                PubMed: result.providers?.PubMed || "unknown",
                "Europe PMC": result.providers?.["Europe PMC"] || "unknown"
            });

        } catch (err) {
            console.error("Research search error:", err);

            setArticles([]);

            setError(
                err.response?.data?.detail ||
                err.message ||
                "Unable to fetch research articles. Please try again."
            );

            setProviderStatus({
                PubMed: "unavailable",
                "Europe PMC": "unavailable"
            });

        } finally {
            setLoading(false);
        }
    };

    // =========================================
    // LOAD RESEARCH CONVERSATIONS
    // =========================================

    const loadResearchConversations = async () => {
        try {
            setHistoryLoading(true);

            const response = await API.get(
                "/api/research/conversations"
            );

            setConversations(response.data.conversations || []);

        } catch (err) {
            console.error("Conversation history error:", err);
        } finally {
            setHistoryLoading(false);
        }
    };


    // Load history when ResearchPage mounts
    useEffect(() => {
        loadResearchConversations();
    }, []);


    // =========================================
    // CREATE NEW RESEARCH CONVERSATION
    // =========================================

    const createResearchConversation = async (article) => {

        const payload = {
            article_title: article.title || "Title unavailable",
            article_abstract: article.abstract,
            source: article.source || null,
            pmid: article.pmid || null,
            doi: article.doi || null,
            journal: article.journal || null,
            publication_year: article.publication_year || null,
            article_url: article.url || null
        };

        const response = await API.post(
            "/api/research/conversations",
            payload
        );

        const conversation = response.data.conversation;

        setCurrentConversationId(conversation.id);

        await loadResearchConversations();

        return conversation;
    };


    // =========================================
    // LOAD EXISTING CONVERSATION
    // =========================================

    const openExistingConversation = async (conversationId) => {

        try {
            setConversationLoading(true);
            setChatError("");

            const response = await API.get(
                `/api/research/conversations/${conversationId}`
            );

            const conversation = response.data.conversation;
            const messages = response.data.messages || [];

            setCurrentConversationId(conversation.id);

            setSelectedChatArticle({
                title: conversation.article_title,
                abstract: conversation.article_abstract,
                source: conversation.source,
                pmid: conversation.pmid,
                doi: conversation.doi,
                journal: conversation.journal,
                publication_year: conversation.publication_year,
                url: conversation.article_url
            });

            setChatMessages(
                messages.map((message) => ({
                    id: message.id,
                    role: message.role,
                    content: message.content
                }))
            );

            setChatQuestion("");

        } catch (err) {
            console.error("Loading conversation error:", err);

            setChatError(
                err.response?.data?.detail ||
                "Unable to load this conversation."
            );

        } finally {
            setConversationLoading(false);
        }
    };


    // =========================================
    // DELETE CONVERSATION
    // =========================================

    const deleteResearchConversation = async (conversationId) => {

        try {
            setDeletingConversationId(conversationId);

            await API.delete(
                `/api/research/conversations/${conversationId}`
            );

            setConversations((previous) =>
                previous.filter(
                    (conversation) => conversation.id !== conversationId
                )
            );

            if (currentConversationId === conversationId) {
                setCurrentConversationId(null);
                setSelectedChatArticle(null);
                setChatMessages([]);
                setChatQuestion("");
                setChatError("");
            }

        } catch (err) {
            console.error("Delete conversation error:", err);

            setChatError(
                err.response?.data?.detail ||
                "Unable to delete this conversation."
            );

        } finally {
            setDeletingConversationId(null);
        }
    };

    // =========================================
    // ARTICLE HELPERS
    // =========================================

    const getArticleId = (article, index) => {
        return (
            article.pmid ||
            article.doi ||
            `${article.title}-${index}`
        );
    };

    const formatAuthors = (authors) => {
        if (!authors) {
            return "Authors unavailable";
        }

        if (Array.isArray(authors)) {
            return authors.length
                ? authors.join(", ")
                : "Authors unavailable";
        }

        return authors;
    };

    const toggleAbstract = (articleId) => {
        setExpandedArticles((previous) =>
            previous.includes(articleId)
                ? previous.filter((id) => id !== articleId)
                : [...previous, articleId]
        );
    };

    // =========================================
    // FILTER ARTICLES
    // =========================================

    const filteredArticles = articles.filter((article) => {
        if (activeFilter === "All") {
            return true;
        }

        return (
            article.source?.toLowerCase() ===
            activeFilter.toLowerCase()
        );
    });

    // =========================================
    // SUMMARIZE ARTICLE
    // =========================================

    const handleSummarize = async (article, articleId) => {
        if (!article.abstract?.trim()) {
            setSummaryError(
                "This article does not have an available abstract."
            );
            setSummaryData(null);
            return;
        }

        try {
            setSummarizingArticleId(articleId);
            setSummaryError("");
            setSummaryData(null);

            const response = await API.post(
                "/api/research/summarize",
                {
                    title: article.title || "Title unavailable",
                    abstract: article.abstract,
                    source: article.source || null,
                    authors: article.authors || null,
                    journal: article.journal || null,
                    publication_year:
                        article.publication_year || null,
                    pmid: article.pmid || null,
                    doi: article.doi || null,
                    url: article.url || null
                }
            );

            setSummaryData(response.data.summary);

        } catch (err) {
            console.error("Summarization error:", err);

            setSummaryError(
                err.response?.data?.detail ||
                "Unable to generate the research summary."
            );

        } finally {
            setSummarizingArticleId(null);
        }
    };

    // =========================================
    // CLOSE SUMMARY MODAL
    // =========================================

    const closeSummary = () => {
        setSummaryData(null);
        setSummaryError("");
    };

    // =========================================
    // OPEN RESEARCH CHAT
    // =========================================

    const openResearchChat = async (article) => {

        setSelectedChatArticle(article);

        setChatMessages([]);
        setChatQuestion("");
        setChatError("");

        setCurrentConversationId(null);

        try {
            setConversationLoading(true);

            await createResearchConversation(article);

        } catch (err) {
            console.error("Creating conversation error:", err);

            setChatError(
                err.response?.data?.detail ||
                "Unable to create a research conversation."
            );

        } finally {
            setConversationLoading(false);
        }
    };

    // =========================================
    // CLOSE RESEARCH CHAT
    // =========================================

    const closeResearchChat = () => {
        if (chatLoading || conversationLoading) {
            return;
        }

        setSelectedChatArticle(null);
        setCurrentConversationId(null);

        setChatMessages([]);
        setChatQuestion("");
        setChatError("");
    };

    // =========================================
    // ASK RESEARCH QUESTION
    // =========================================

    const handleResearchChat = async (e) => {

        e.preventDefault();

        const question = chatQuestion.trim();

        if (
            !question ||
            !selectedChatArticle ||
            !currentConversationId ||
            chatLoading
        ) {
            return;
        }

        const userMessage = {
            role: "user",
            content: question
        };

        try {
            setChatLoading(true);
            setChatError("");
            setChatQuestion("");

            // Display user message immediately
            setChatMessages((previous) => [
                ...previous,
                userMessage
            ]);

            const response = await API.post(
                `/api/research/conversations/${currentConversationId}/messages`,
                {
                    question
                }
            );

            const assistantMessage =
                response.data.assistant_message;

            if (!assistantMessage?.content) {
                throw new Error(
                    "The server returned an invalid assistant response."
                );
            }

            setChatMessages((previous) => [
                ...previous,
                {
                    id: assistantMessage.id,
                    role: "assistant",
                    content: assistantMessage.content
                }
            ]);

            // Refresh sidebar after conversation activity
            await loadResearchConversations();

        } catch (err) {
            console.error("Research chatbot error:", err);

            // Keep the user's message visible.
            // Restore the question so it can be retried.
            setChatQuestion(question);

            setChatError(
                err.response?.data?.detail ||
                err.message ||
                "Unable to get an answer. Please try again."
            );

        } finally {
            setChatLoading(false);
        }
    };
    // =========================================
    // PROVIDER STATUS LABEL
    // =========================================

    const getProviderStatusLabel = (status) => {
        switch (status) {
            case "success":
                return "Available";

            case "unavailable":
                return "Temporarily unavailable";

            case "loading":
                return "Checking...";

            default:
                return "Unknown";
        }
    };

    // =========================================
    // RENDER
    // =========================================

    return (
        <div className="research-page">

            {/* =================================
                HEADER
            ================================= */}

            <div className="research-header">

                <p className="research-eyebrow">
                    MEDINTEL AI
                </p>

                <h1>Research Explorer</h1>

                <p className="research-subtitle">
                    Explore biomedical literature from PubMed
                    and Europe PMC.
                </p>

            </div>

            {/* =================================
                SEARCH FORM
            ================================= */}

            <form
                className="research-search"
                onSubmit={searchResearch}
            >

                <div className="search-input-wrapper">

                    <input
                        type="text"
                        placeholder="Search biomedical research..."
                        value={query}
                        onChange={(e) =>
                            setQuery(e.target.value)
                        }
                    />

                    <button
                        type="submit"
                        disabled={loading}
                    >
                        {loading ? "Searching..." : "Search"}
                    </button>

                </div>

                <p className="search-hint">
                    Example: Type 2 diabetes mellitus,
                    cardiovascular disease, hypertension
                </p>

            </form>

            {/* =================================
                ERROR MESSAGE
            ================================= */}

            {/* ERROR MESSAGE */}

            {error && (
                <div className="research-error">
                    <div>
                        <strong>Research search failed</strong>
                        <p>{error}</p>
                    </div>

                    <button
                        type="button"
                        className="retry-search-btn"
                        onClick={() => searchResearch()}
                        disabled={loading}
                    >
                        {loading ? "Retrying..." : "Retry Search"}
                    </button>
                </div>
            )}

            {/* =================================
                PROVIDER STATUS
            ================================= */}

            {hasSearched && (
                <div className="provider-status-container">

                    <div className="provider-status-heading">
                        Database connection status
                    </div>

                    {["PubMed", "Europe PMC"].map((provider) => {

                        const status =
                            providerStatus[provider] || "unknown";

                        return (
                            <div
                                key={provider}
                                className="provider-status-item"
                            >

                                <span className="provider-name">
                                    {provider}
                                </span>

                                <span
                                    className={`provider-status-badge ${status}`}
                                >
                                    {getProviderStatusLabel(status)}
                                </span>

                            </div>
                        );
                    })}

                    {!loading &&
                        (
                            providerStatus.PubMed === "unavailable" ||
                            providerStatus["Europe PMC"] === "unavailable"
                        ) && (

                            <div className="provider-warning">
                                <strong>Partial database availability</strong>

                                <p>
                                    {[
                                        providerStatus.PubMed === "unavailable"
                                            ? "PubMed"
                                            : null,
                                        providerStatus["Europe PMC"] === "unavailable"
                                            ? "Europe PMC"
                                            : null
                                    ]
                                        .filter(Boolean)
                                        .join(" and ")}
                                    {" "}could not be reached. Results from available
                                    databases are still displayed.
                                </p>
                            </div>
                        )}

                </div>
            )}

            {/* =================================
                LOADING
            ================================= */}

            {loading && (
                <div className="research-loading">
                    Searching biomedical databases...
                </div>
            )}

            {/* =================================
                SEARCH RESULTS
            ================================= */}

            {!loading && hasSearched && !error && (

                <div className="research-results">

                    <div className="results-header">

                        <div>
                            <h2>Search Results</h2>

                            <p>
                                {filteredArticles.length} articles found
                            </p>
                        </div>

                        {/* Filters */}
                        <div className="research-filters">

                            {[
                                "All",
                                "PubMed",
                                "Europe PMC"
                            ].map((filter) => (

                                <button
                                    key={filter}
                                    type="button"
                                    className={
                                        activeFilter === filter
                                            ? "filter-btn active"
                                            : "filter-btn"
                                    }
                                    onClick={() =>
                                        setActiveFilter(filter)
                                    }
                                >
                                    {filter}
                                </button>

                            ))}

                        </div>

                    </div>

                    {/* No Results */}
                    {filteredArticles.length === 0 ? (

                        <div className="research-empty">
                            <h3>No articles found</h3>

                            <p>
                                {articles.length === 0
                                    ? "Neither database returned matching articles for this search."
                                    : `No articles are available from ${activeFilter}. Try selecting All or another database.`}
                            </p>
                        </div>

                    ) : (

                        <div className="article-list">

                            {filteredArticles.map((article, index) => {

                                const articleId = getArticleId(
                                    article,
                                    index
                                );

                                const isExpanded =
                                    expandedArticles.includes(articleId);

                                // Independent summarization state
                                // for each article card.
                                const isSummarizing =
                                    summarizingArticleId === articleId;

                                return (

                                    <article
                                        className="article-card"
                                        key={articleId}
                                    >

                                        {/* Article Source */}
                                        <div className="article-top">

                                            <span className="article-source">
                                                {article.source || "Unknown source"}
                                            </span>

                                            {article.is_future_dated && (
                                                <span className="future-warning">
                                                    Future-dated publication
                                                </span>
                                            )}

                                        </div>

                                        {/* Title */}
                                        <h3>
                                            {article.title || "Title unavailable"}
                                        </h3>

                                        {/* Authors */}
                                        <p className="article-authors">
                                            {formatAuthors(article.authors)}
                                        </p>

                                        {/* Metadata */}
                                        <div className="article-metadata">

                                            <span>
                                                {article.journal ||
                                                    "Journal unavailable"}
                                            </span>

                                            <span>
                                                {article.publication_year ||
                                                    "Year unavailable"}
                                            </span>

                                            {article.pmid && (
                                                <span>
                                                    PMID: {article.pmid}
                                                </span>
                                            )}

                                        </div>

                                        {/* Abstract */}
                                        <div className="article-abstract">

                                            <h4>Abstract</h4>

                                            <p>
                                                {article.abstract
                                                    ? isExpanded
                                                        ? article.abstract
                                                        : `${article.abstract.slice(0, 350)}${article.abstract.length > 350 ? "..." : ""}`
                                                    : "Abstract not available."}
                                            </p>

                                            {article.abstract &&
                                                article.abstract.length > 350 && (

                                                    <button
                                                        type="button"
                                                        className="read-more-btn"
                                                        onClick={() =>
                                                            toggleAbstract(articleId)
                                                        }
                                                    >
                                                        {isExpanded
                                                            ? "Show less"
                                                            : "Read more"}
                                                    </button>

                                                )}

                                        </div>

                                        {/* AI ACTIONS */}
                                        <div className="article-ai-actions">

                                            {/* Summarize */}
                                            <button
                                                type="button"
                                                className="summarize-btn"
                                                disabled={
                                                    isSummarizing ||
                                                    !article.abstract?.trim()
                                                }
                                                onClick={() =>
                                                    handleSummarize(
                                                        article,
                                                        articleId
                                                    )
                                                }
                                            >
                                                {isSummarizing
                                                    ? "Generating Summary..."
                                                    : "✨ Summarize Article"}
                                            </button>

                                            {/* Chat */}
                                            <button
                                                type="button"
                                                className="research-chat-btn"
                                                disabled={
                                                    !article.abstract?.trim()
                                                }
                                                onClick={() =>
                                                    openResearchChat(article)
                                                }
                                            >
                                                💬 Chat About This Article
                                            </button>

                                        </div>

                                        {/* Article Footer */}
                                        <div className="article-footer">

                                            <div className="article-doi">
                                                {article.doi
                                                    ? `DOI: ${article.doi}`
                                                    : "DOI unavailable"}
                                            </div>

                                            {article.url && (
                                                <a
                                                    href={article.url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="article-link"
                                                >
                                                    View Original Article ↗
                                                </a>
                                            )}

                                        </div>

                                    </article>

                                );
                            })}

                        </div>

                    )}

                </div>

            )}

            {/* =================================
                INITIAL STATE
            ================================= */}

            {!hasSearched && !loading && (

                <div className="research-welcome">

                    <h2>Discover Medical Research</h2>

                    <p>
                        Search scientific publications and explore
                        biomedical literature from trusted research
                        databases.
                    </p>

                </div>

            )}

            {/* =================================
                RESEARCH DISCLAIMER
            ================================= */}

            <div className="research-disclaimer">

                Research articles are external literature and are
                separate from patient records uploaded to MediIntel.
                They should not be interpreted as patient-specific
                medical advice.

            </div>

            {/* =================================
                AI SUMMARY MODAL
            ================================= */}

            {(summaryData || summaryError) && (

                <div
                    className="summary-modal-overlay"
                    onClick={closeSummary}
                >

                    <div
                        className="summary-modal"
                        onClick={(e) => e.stopPropagation()}
                    >

                        {/* Header */}
                        <div className="summary-modal-header">

                            <div>

                                <p className="research-eyebrow">
                                    MEDINTEL AI
                                </p>

                                <h2>AI Research Summary</h2>

                            </div>

                            <button
                                type="button"
                                className="summary-close-btn"
                                onClick={closeSummary}
                                aria-label="Close summary"
                            >
                                ×
                            </button>

                        </div>

                        {/* Error */}
                        {summaryError && (
                            <div className="research-error">
                                {summaryError}
                            </div>
                        )}

                        {/* Summary */}
                        {summaryData && (

                            <>

                                <div className="summary-article-info">

                                    <h3>
                                        {summaryData.article_title}
                                    </h3>

                                    <div className="article-metadata">

                                        <span>
                                            {summaryData.source}
                                        </span>

                                        <span>
                                            {summaryData.publication_year}
                                        </span>

                                        {summaryData.pmid && (
                                            <span>
                                                PMID: {summaryData.pmid}
                                            </span>
                                        )}

                                    </div>

                                </div>

                                <div className="summary-content">

                                    <h3>Research Analysis</h3>

                                    <div className="summary-text">

                                        {(summaryData.summary || "")
                                            .split("\n")
                                            .map((line, index) => {

                                                const trimmedLine =
                                                    line.trim();

                                                if (!trimmedLine) {
                                                    return (
                                                        <div
                                                            key={index}
                                                            className="summary-spacer"
                                                        />
                                                    );
                                                }

                                                if (
                                                    trimmedLine.startsWith("##")
                                                ) {
                                                    return (
                                                        <h4 key={index}>
                                                            {trimmedLine.replace(
                                                                /^#+\s*/,
                                                                ""
                                                            )}
                                                        </h4>
                                                    );
                                                }

                                                return (
                                                    <p key={index}>
                                                        {trimmedLine.replace(
                                                            /\*\*/g,
                                                            ""
                                                        )}
                                                    </p>
                                                );
                                            })}

                                    </div>

                                </div>

                                <div className="summary-basis">

                                    <strong>Summary based on:</strong>{" "}

                                    {summaryData.summary_basis ||
                                        summaryData.answer_basis ||
                                        "Article abstract"}

                                </div>

                                <div className="summary-modal-footer">

                                    {summaryData.doi && (
                                        <span>
                                            DOI: {summaryData.doi}
                                        </span>
                                    )}

                                    {summaryData.url && (
                                        <a
                                            href={summaryData.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="article-link"
                                        >
                                            View Original Article ↗
                                        </a>
                                    )}

                                </div>

                            </>

                        )}

                    </div>

                </div>

            )}

            {/* =================================
                RESEARCH CHATBOT MODAL
            ================================= */}

            {selectedChatArticle && (

                <div
                    className="research-chat-overlay"
                    onClick={closeResearchChat}
                >

                    <div
                        className="research-chat-modal"
                        onClick={(e) => e.stopPropagation()}
                    >

                        {/* Chat Header */}
                        <div className="research-chat-header">
                            <div className="research-chat-actions">

                                <button
                                    type="button"
                                    onClick={() => openResearchChat(selectedChatArticle)}
                                    disabled={conversationLoading || chatLoading}
                                >
                                    + New Chat
                                </button>

                            </div>
                            <div>

                                <p className="research-eyebrow">
                                    MEDINTEL AI
                                </p>

                                <h2>Research Assistant</h2>

                                <p className="research-chat-article-title">
                                    {selectedChatArticle.title}
                                </p>

                            </div>

                            <button
                                type="button"
                                className="summary-close-btn"
                                onClick={closeResearchChat}
                                disabled={chatLoading}
                                aria-label="Close chatbot"
                            >
                                ×
                            </button>

                        </div>
                        {/* =================================
    SAVED CONVERSATION HISTORY
================================= */}

                        <div className="research-conversation-history">

                            <div className="conversation-history-header">
                                <h3>Research History</h3>

                                <button
                                    type="button"
                                    onClick={() => openResearchChat(selectedChatArticle)}
                                    disabled={conversationLoading || chatLoading}
                                >
                                    + New
                                </button>
                            </div>

                            {historyLoading ? (

                                <p>Loading conversations...</p>

                            ) : conversations.length === 0 ? (

                                <p>No saved conversations yet.</p>

                            ) : (

                                <div className="conversation-history-list">

                                    {conversations.map((conversation) => (

                                        <div
                                            key={conversation.id}
                                            className={
                                                `conversation-history-item ${currentConversationId === conversation.id
                                                    ? "active"
                                                    : ""
                                                }`
                                            }
                                        >

                                            <button
                                                type="button"
                                                className="conversation-select-btn"
                                                onClick={() =>
                                                    openExistingConversation(conversation.id)
                                                }
                                                disabled={conversationLoading || chatLoading}
                                            >
                                                <span>
                                                    {conversation.article_title}
                                                </span>

                                                <small>
                                                    {new Date(
                                                        conversation.updated_at
                                                    ).toLocaleDateString()}
                                                </small>

                                            </button>

                                            <button
                                                type="button"
                                                className="conversation-delete-btn"
                                                onClick={() =>
                                                    deleteResearchConversation(conversation.id)
                                                }
                                                disabled={
                                                    deletingConversationId === conversation.id
                                                }
                                                title="Delete conversation"
                                            >
                                                {deletingConversationId === conversation.id
                                                    ? "..."
                                                    : "×"}
                                            </button>

                                        </div>

                                    ))}

                                </div>

                            )}

                        </div>
                        {/* Chat Messages */}
                        <div className="research-chat-messages">
                            {conversationLoading && (
                                <div className="research-loading">
                                    Loading conversation...
                                </div>
                            )}
                            {chatMessages.length === 0 && (

                                <div className="research-chat-welcome">

                                    <h3>
                                        Ask questions about this article
                                    </h3>

                                    <p>
                                        I can explain the research objective,
                                        methodology, findings and scientific
                                        terminology using the supplied abstract.
                                    </p>

                                    <p className="chat-example">
                                        Example: What is the main objective
                                        of this research?
                                    </p>

                                </div>

                            )}

                            {chatMessages.map((message, index) => (

                                <div
                                    key={index}
                                    className={`chat-message ${message.role === "user"
                                        ? "user-message"
                                        : "assistant-message"
                                        }`}
                                >

                                    <span className="chat-message-role">
                                        {message.role === "user"
                                            ? "You"
                                            : "MediIntel AI"}
                                    </span>

                                    <p>
                                        {message.content}
                                    </p>

                                </div>

                            ))}

                            {/* AI Loading */}
                            {chatLoading && (

                                <div className="chat-message assistant-message">

                                    <span className="chat-message-role">
                                        MediIntel AI
                                    </span>

                                    <p>
                                        Analyzing the article abstract...
                                    </p>

                                </div>

                            )}

                        </div>

                        {/* Chat Error */}
                        {chatError && (
                            <div className="research-error chat-error">
                                {chatError}
                            </div>
                        )}

                        {/* Chat Input */}
                        <form
                            className="research-chat-form"
                            onSubmit={handleResearchChat}
                        >

                            <textarea
                                value={chatQuestion}
                                onChange={(e) =>
                                    setChatQuestion(e.target.value)
                                }
                                placeholder="Ask something about this research article..."
                                rows={2}
                                disabled={chatLoading}
                            />

                            <button
                                type="submit"
                                disabled={
                                    chatLoading ||
                                    !chatQuestion.trim()
                                }
                            >
                                {chatLoading ? "Thinking..." : "Send"}
                            </button>

                        </form>

                        {/* Chat Disclaimer */}
                        <div className="research-chat-footer">

                            Answers are based on the supplied article
                            abstract and metadata, not necessarily the
                            full paper.

                        </div>

                    </div>

                </div>

            )}

        </div>
    );
}

export default ResearchPage;
