[cite_start]That document outlines the architecture, migration steps, and deployment guide for a new unified Flask backend named **Healix Backend**[cite: 148, 149]. [cite_start]This new backend consolidates three former separate services (chatbot, configuration, and email alerts) into a single, production-ready application[cite: 149, 327].

Here is a summary of the key information, organized into readable sections.

---

## 🚀 Unified Backend Overview

[cite_start]The **Healix Backend** is a production-ready Flask application designed for deployment on Fly.io[cite: 149].

* [cite_start]**Goal:** Consolidate the chatbot, configuration management, and email alert services into a single unified application[cite: 149].
* [cite_start]**Benefits:** This results in a single backend process, easier deployment/scaling, centralized logging, and improved error handling[cite: 327, 328, 329, 330].
* [cite_start]**Core Technology:** Built with Flask, using Gunicorn for production and Groq AI (Llama 3.1 8B Instant) for the chatbot[cite: 169, 175, 86].

### Component Responsibilities

| Component | Responsibility |
| :--- | :--- |
| **`app.py`** | [cite_start]Main entry point; creates Flask app, registers blueprints, sets up CORS, provides aggregated health check, and includes backward-compatible legacy routes[cite: 61, 62, 63, 64, 65, 66]. |
| **`blueprints/`** | [cite_start]Contains Flask Blueprints for API routes[cite: 48]: |
| `chatbot_bp.py` | [cite_start]Chatbot API routes (`/chatbot/api/chat`, `/chatbot/health`)[cite: 68, 69, 70]. |
| `config_bp.py` | [cite_start]Configuration management routes (`/config/read`, `/config/write`, `/config/clear`, `/config/health`)[cite: 71, 72, 73, 74, 75]. |
| `email_bp.py` | [cite_start]Email service routes (e.g., `/email/service/status`, `/email/health`)[cite: 76, 77, 82]. |
| **`services/`** | [cite_start]Contains business logic and external API wrappers[cite: 54]: |
| `groq_service.py` | [cite_start]Initializes Groq client, processes chat messages[cite: 84, 85]. |
| `email_service.py` | [cite_start]Fetches patient data from **Firebase Realtime Database**, generates alerts, and sends emails via **yagmail**[cite: 89, 90, 93]. |
| `config_manager.py` | [cite_start]Manages `config.json` file operations[cite: 95, 96]. |

---

## 💻 Frontend Migration Summary

[cite_start]The frontend needs to update its API URLs to point to the new single backend running on port **8080** (default)[cite: 262].

### Required Frontend URL Updates (Local)

[cite_start]The document lists the required changes to frontend files, all moving from various ports (5000, 5002, 5003) to a unified port **8080** using the backward-compatible legacy routes[cite: 3, 4, 6, 8, 269, 270, 272].

| Frontend File | Current URL(s) | Change To (Unified URL) |
| :--- | :--- | :--- |
| `src/components/dashboard/ChatbotPanel.tsx` | [cite_start]`http://127.0.0.1:5000/api/chat`[cite: 3]; [cite_start]`http://127.0.0.1:5000/health` [cite: 4] | [cite_start]`http://127.0.0.1:8080/api/chat`[cite: 3]; [cite_start]`http://127.0.0.1:8080/health` [cite: 4] |
| `src/lib/configStorage.ts` | [cite_start]`['http://127.0.0.1:5002/api/config', 'http://127.0.0.1:5000/api/config']` [cite: 6] | [cite_start]`['http://127.0.0.1:8080/api/config']` [cite: 6] |
| `src/components/dashboard/PatientOverview.tsx` | [cite_start]`http://127.0.0.1:5003/api/email-service` [cite: 8] | [cite_start]`http://127.0.0.1:8080/api/email-service` [cite: 8] |

[cite_start]**Note:** The backend maintains full backward compatibility with the existing frontend via legacy routes like `/api/chat`, `/api/config/*`, and `/api/email-service/*`[cite: 125, 126, 127, 128].

---

## 🔑 Environment Variables

[cite_start]All sensitive data must be loaded from environment variables and should not be hardcoded[cite: 119, 143, 255]. [cite_start]For Fly.io deployment, these are set as secrets[cite: 382].

| Variable | Description |
| :--- | :--- |
| `GROQ_API_KEY` | [cite_start]Groq AI API key (required for chatbot)[cite: 120, 179]. |
| `EMAIL_APP_PASSWORD` | [cite_start]Gmail App Password (required for email sending)[cite: 121, 180]. |
| `FIREBASE_DATABASE_URL` | [cite_start]Firebase Realtime Database URL (required for email alerts)[cite: 122, 183]. |
| `PORT` | [cite_start]Server port (default: 8080)[cite: 123, 178]. |
| *Additional Firebase variables* | [cite_start]`FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, etc., are also required for the Firebase configuration[cite: 181, 182, 184, 407]. |

---

## ✅ Status and Next Steps

### Already Completed

* [cite_start]`config.json` is verified to exist and have the correct structure in `backend/`[cite: 24].
* [cite_start]`.env` is already in `backend/.gitignore`[cite: 25].

### Not Done (Requires Action)

* [cite_start]**Frontend URL updates:** The changes listed in the table above still need to be made in the frontend files[cite: 1, 2, 5, 7].
* [cite_start]**Testing Locally:** The backend has not been verified locally (e.g., testing startup, health check, chatbot, config, and email service)[cite: 9, 11, 12, 13, 14, 15].
* [cite_start]**Optional Improvements:** Old, unused Python server files (e.g., `server_chatbot.py`, `email_server.py`) are still present and should be removed[cite: 16, 17, 18, 19, 20, 21].

### Cannot Verify (Requires Manual Check)

* [cite_start]Fly.io deployment and production frontend URLs[cite: 27, 28].
* [cite_start]Firebase URL and testing the email service[cite: 29, 30].

---

Would you like me to generate the commands for testing the local backend startup and health check, based on the provided guide?