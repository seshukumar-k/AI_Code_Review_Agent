
const express = require("express");
const cors = require("cors");
const dotenv = require("dotenv");

dotenv.config();

const app = express();

// Middleware
app.use(cors({
    origin: "http://localhost:5173"
}));

app.use(express.json());

// Configuration
const PORT = process.env.PORT || 5000;
const AI_LAYER_URL = process.env.AI_LAYER_URL || "http://localhost:3000";

// Home route
app.get("/", (req, res) => {
    res.json({
        message: "AI Code Review Agent Backend is running"
    });
});

// Health check
app.get("/health", (req, res) => {
    res.json({
        status: "success",
        message: "Backend is working"
    });
});

// Code review route
app.post("/review", async (req, res) => {

    try {
        const { code, language } = req.body;

        // Validate input
        if (!code || typeof code !== "string" || !code.trim()) {
            return res.status(400).json({
                status: "error",
                message: "Please provide code to review"
            });
        }

        const selectedLanguage = language || "python";

        // Send code to Python AI layer
        const response = await fetch(`${AI_LAYER_URL}/review`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                code: code,
                language: selectedLanguage
            })
        });

        const result = await response.json();

        // Forward AI layer response
        return res.status(response.status).json(result);

    } catch (error) {
        console.error("Backend error:", error.message);

        return res.status(502).json({
            status: "error",
            message: "Unable to connect to AI review service"
        });
    }
});

// Start server
app.listen(PORT, () => {
    console.log(`Backend server running at http://localhost:${PORT}`);
});
