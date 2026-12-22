
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";

import API from "../services/api";
import "./ChatPage.css";


function ChatPage() {

    const { documentId } = useParams();

    const [conversationId, setConversationId] = useState(null);
    const [conversations, setConversations] = useState([]);

    const [question, setQuestion] = useState("");
    const [messages, setMessages] = useState([]);

    const [loading, setLoading] = useState(false);
    const [initializing, setInitializing] = useState(true);

    const [error, setError] = useState("");


    // Load messages for a selected conversation
    const loadMessages = async (id) => {

        try {

            const response = await API.get(
                `/api/conversations/${id}/messages`
            );

            setMessages(
                response.data.map((message) => ({
                    role: message.role,
                    content: message.content,
                    sources: message.sources || []
                }))
            );

        } catch (err) {

            console.error("Message loading error:", err);

            setError(
                err.response?.data?.detail ||
                "Unable to load conversation messages."
            );

        }

    };


    // Load existing conversations or create a new one
    const initializeChat = async () => {

        try {

            setInitializing(true);
            setError("");

            const response = await API.get(
                `/api/documents/${documentId}/conversations`
            );

            const existingConversations = response.data;

            setConversations(existingConversations);

            if (existingConversations.length > 0) {

                const latestConversation = existingConversations[0];

                setConversationId(latestConversation.id);

                await loadMessages(latestConversation.id);

            } else {

                const newConversation = await API.post(
                    `/api/documents/${documentId}/conversations`,
                    {
                        title: "New conversation"
                    }
                );

                setConversationId(newConversation.data.id);

                setConversations([newConversation.data]);

                setMessages([]);

            }

        } catch (err) {

            console.error("Chat initialization error:", err);

            setError(
                err.response?.data?.detail ||
                "Unable to initialize document chat."
            );

        } finally {

            setInitializing(false);

        }

    };


    // Initialize chat when document changes
    useEffect(() => {

        initializeChat();

    }, [documentId]);


    // Create a new conversation
    const createNewConversation = async () => {

        if (loading || initializing) return;

        try {

            setError("");
            setInitializing(true);

            const response = await API.post(
                `/api/documents/${documentId}/conversations`,
                {
                    title: "New conversation"
                }
            );

            const newConversation = response.data;

            setConversations(previous => [
                newConversation,
                ...previous
            ]);

            setConversationId(newConversation.id);

            setMessages([]);

            setQuestion("");

        } catch (err) {

            console.error("New conversation error:", err);

            setError(
                err.response?.data?.detail ||
                "Unable to create a new conversation."
            );

        } finally {

            setInitializing(false);

        }

    };


    // Switch between saved conversations
    const switchConversation = async (id) => {

        if (loading || initializing || id === conversationId) {
            return;
        }

        try {

            setError("");
            setInitializing(true);

            setConversationId(id);

            setMessages([]);

            setQuestion("");

            await loadMessages(id);

        } finally {

            setInitializing(false);

        }

    };


    // Send a question to the RAG chatbot
    const sendMessage = async (event) => {

        event.preventDefault();

        const userQuestion = question.trim();

        if (
            !userQuestion ||
            loading ||
            initializing ||
            !conversationId
        ) {
            return;
        }

        setError("");
        setQuestion("");

        // Display user question immediately
        setMessages(previous => [
            ...previous,
            {
                role: "user",
                content: userQuestion
            }
        ]);

        setLoading(true);

        try {

            // Call authenticated chat API
            const response = await API.post(
                `/api/documents/${documentId}/chat`,
                {
                    question: userQuestion,
                    conversation_id: conversationId
                }
            );

            const data = response.data;

            // Display AI response
            setMessages(previous => [
                ...previous,
                {
                    role: "assistant",
                    content: data.answer,
                    sources: data.sources || []
                }
            ]);

            // Refresh conversations to retrieve updated title
            try {

                const conversationsResponse = await API.get(
                    `/api/documents/${documentId}/conversations`
                );

                setConversations(conversationsResponse.data);

            } catch (refreshError) {

                console.error(
                    "Unable to refresh conversation titles:",
                    refreshError
                );

            }

        } catch (err) {

            console.error("Chat API error:", err);

            // Remove optimistic user message if request failed
            setMessages(previous => previous.slice(0, -1));

            setError(
                err.response?.data?.detail ||
                "Unable to get an answer. Please try again."
            );

            setQuestion(userQuestion);

        } finally {

            setLoading(false);

        }

    };


    // Loading screen
    if (initializing) {

        return (
            <div className="chat-loading">
                Loading your conversation...
            </div>
        );

    }


    return (

        <div className="chat-page">

            {/* HEADER */}
            <header className="chat-header">

                <div>
                    <h1>MediIntel AI</h1>
                    <p>Medical Document Assistant</p>
                </div>

                <span className="document-badge">
                    Document #{documentId}
                </span>

            </header>


            <main className="chat-container">


                {/* CHAT TITLE */}
                <div className="chat-title">

                    <h2>Ask your document</h2>

                    <p>
                        Ask questions about your uploaded medical document.
                    </p>

                </div>


                {/* CONVERSATION HISTORY */}
                <div className="conversation-history">

                    <div className="conversation-heading">

                        <h3>Conversations</h3>

                        <button
                            type="button"
                            className="new-conversation-btn"
                            onClick={createNewConversation}
                            disabled={loading || initializing}
                        >
                            + New Conversation
                        </button>

                    </div>


                    {conversations.map((conversation) => (

                        <button
                            type="button"
                            key={conversation.id}
                            className={
                                conversationId === conversation.id
                                    ? "conversation-item active"
                                    : "conversation-item"
                            }
                            disabled={loading || initializing}
                            onClick={() =>
                                switchConversation(conversation.id)
                            }
                        >
                            {conversation.title}

                        </button>

                    ))}

                </div>


                {/* CHAT MESSAGES */}
                <section className="chat-messages">


                    {/* WELCOME SCREEN */}
                    {messages.length === 0 && (

                        <div className="chat-welcome">

                            <div className="welcome-icon">
                                ✦
                            </div>

                            <h3>Hello! I'm MediIntel AI.</h3>

                            <p>
                                Ask me a question about this document.
                            </p>


                            <div className="suggested-questions">

                                <button
                                    type="button"
                                    onClick={() =>
                                        setQuestion(
                                            "What is the hemoglobin level?"
                                        )
                                    }
                                >
                                    What is the hemoglobin level?
                                </button>


                                <button
                                    type="button"
                                    onClick={() =>
                                        setQuestion(
                                            "Which medications are mentioned?"
                                        )
                                    }
                                >
                                    Which medications are mentioned?
                                </button>


                                <button
                                    type="button"
                                    onClick={() =>
                                        setQuestion(
                                            "What is the RBC count?"
                                        )
                                    }
                                >
                                    What is the RBC count?
                                </button>

                            </div>

                        </div>

                    )}


                    {/* MESSAGE HISTORY */}
                    {messages.map((message, index) => (

                        <div
                            className={`message-row ${message.role}`}
                            key={index}
                        >

                            <div className="message-avatar">

                                {message.role === "user" ? "You" : "AI"}

                            </div>


                            <div className="message-content">

                                <div className="message-bubble">

                                    {message.role === "assistant" ? (

                                        <ReactMarkdown>
                                            {message.content}
                                        </ReactMarkdown>

                                    ) : (

                                        message.content

                                    )}

                                </div>


                                {/* SOURCE CITATIONS */}
                                {message.role === "assistant" &&
                                    message.sources?.length > 0 && (

                                    <div className="message-sources">

                                        <strong>Sources</strong>

                                        {message.sources.map(
                                            (source, sourceIndex) => (

                                                <span
                                                    className="source-tag"
                                                    key={`${source.page_id}-${source.chunk_index}-${sourceIndex}`}
                                                >
                                                    📄 Page {source.page_number}
                                                </span>

                                            )
                                        )}

                                    </div>

                                )}

                            </div>

                        </div>

                    ))}


                    {/* LOADING INDICATOR */}
                    {loading && (

                        <div className="message-row assistant">

                            <div className="message-avatar">
                                AI
                            </div>

                            <div className="message-bubble typing">
                                MediIntel is analyzing the document...
                            </div>

                        </div>

                    )}


                    {/* ERROR MESSAGE */}
                    {error && (

                        <div className="chat-error">
                            {error}
                        </div>

                    )}

                </section>


                {/* CHAT INPUT */}
                <form
                    className="chat-input-area"
                    onSubmit={sendMessage}
                >

                    <textarea
                        value={question}
                        onChange={(event) =>
                            setQuestion(event.target.value)
                        }
                        placeholder="Ask a question about this document..."
                        rows={2}
                        maxLength={2000}
                        disabled={loading || !conversationId}
                        onKeyDown={(event) => {

                            if (
                                event.key === "Enter" &&
                                !event.shiftKey
                            ) {

                                event.preventDefault();

                                sendMessage(event);

                            }

                        }}
                    />


                    <button
                        type="submit"
                        disabled={
                            loading ||
                            initializing ||
                            !question.trim() ||
                            !conversationId
                        }
                    >

                        {loading ? "Thinking..." : "Send"}

                    </button>

                </form>


                {/* DISCLAIMER */}
                <p className="chat-disclaimer">

                    MediIntel AI provides document-based information,
                    not medical diagnosis or treatment advice.

                </p>


            </main>

        </div>

    );

}


export default ChatPage;
