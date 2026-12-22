
import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";

import API from "../services/api";
import "./Login.css";

function Login() {

    const navigate = useNavigate();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const handleLogin = async (e) => {

        e.preventDefault();

        setError("");
        setLoading(true);

        try {

            const response = await API.post(
                "/api/auth/login",
                {
                    email: email,
                    password: password
                }
            );

            // Extract JWT from backend response
            const token = response.data.access_token;

            if (!token) {
                throw new Error("Access token not received");
            }

            // Save JWT
            localStorage.setItem(
                "access_token",
                token
            );

            // Redirect after successful login
            navigate("/dashboard");

        } catch (err) {

            console.error("Login error:", err);

            setError(
                err.response?.data?.detail ||
                err.message ||
                "Login failed. Please try again."
            );

        } finally {

            setLoading(false);

        }

    };


    return (

        <div className="login-container">

            <div className="login-card">

                <div className="login-logo">
                    <h1>MediIntel AI</h1>
                    <p>Healthcare Document Intelligence</p>
                </div>

                <h2>Welcome Back</h2>

                <p className="login-subtitle">
                    Sign in to access your medical documents.
                </p>

                <form onSubmit={handleLogin}>

                    <div className="form-group">

                        <label>Email Address</label>

                        <input
                            type="email"
                            placeholder="Enter your email"
                            value={email}
                            onChange={(e) =>
                                setEmail(e.target.value)
                            }
                            required
                        />

                    </div>


                    <div className="form-group">

                        <label>Password</label>

                        <input
                            type="password"
                            placeholder="Enter your password"
                            value={password}
                            onChange={(e) =>
                                setPassword(e.target.value)
                            }
                            required
                        />

                    </div>


                    {error && (
                        <div className="login-error">
                            {error}
                        </div>
                    )}


                    <button
                        type="submit"
                        disabled={loading}
                    >
                        {loading ? "Signing in..." : "Sign In"}
                    </button>
                    <p>
                        Don't have an account? <Link to="/register">Create account</Link>
                    </p>
                </form>

                <p className="login-footer">
                    MediIntel AI · Document Intelligence Platform
                </p>

            </div>

        </div>

    );

}

export default Login;
