# Architecture & System Design

This document details the architectural decisions and design patterns used in the LLM Evaluation Dashboard.

## 1. High-Level Architecture

The system follows a standard modern decoupled web architecture:
- **Client Tier**: React SPA (Single Page Application) built with Vite. Handles presentation, state management, and real-time form validation.
- **API Tier**: FastAPI backend running on Uvicorn. Exposes RESTful endpoints, handles parallel I/O, and enforces schema validation via Pydantic.
- **Data Tier**: MongoDB Atlas. Chosen for its flexible document schema, which is ideal for storing highly variable/nested structures like evaluation dimensions and multi-model responses.

## 2. Core Design Patterns

### The Adapter Pattern (LLM Integration)
To prevent vendor lock-in and simplify testing, the backend heavily relies on the Adapter pattern for its LLM providers.

- **`LLMProvider` Base Class**: Defines an abstract contract (`generate(prompt, config) -> LLMResult`).
- **Concrete Implementations**: `OpenAIProvider`, `GeminiProvider`, and `MockProvider` all implement the base contract, encapsulating their respective SDK specific logic.
- **Benefits**: The business logic inside `prompts.py` has zero knowledge of *how* OpenAI or Gemini works. It relies purely on the interface, making unit testing trivial via the `MockProvider`.

### The Factory Pattern (Provider Registry)
- The system dynamically generates provider instances at runtime via `app.providers.registry.py`.
- **Graceful Degradation**: The registry checks `settings` at startup. If an API key is missing, it simply omits the real provider and falls back to mock models, preventing the backend from crashing in restricted environments.

## 3. Data Flow: Parallel Generation

The most critical path of the application is the `POST /api/prompts/` endpoint, where a user submits a prompt to $N$ models:

1. Request hits FastAPI.
2. Router resolves requested model IDs mapping to provider instances via the Registry.
3. Uses `asyncio.gather()` to dispatch network requests to OpenAI and Gemini **concurrently**.
4. Timeings and token metrics are collected independently for each task.
5. FastAPI constructs the aggregate response and commits the record to MongoDB.

Because of `asyncio`, the total wall-clock time is roughly equal to the slowest model's generation time, rather than $O(N)$ sequential time.

## 4. Frontend Component Hierarchy

- **Context-Free Components**: UI elements like `StarRating` are entirely stateless and generic.
- **Service Layer (`api.js`)**: All `fetch()` logic is centralized. No component performs direct network requests, drastically simplifying error handling and URL configuration.
- **Layout Management**: CSS relies entirely on semantic Vanilla CSS and modern Flexbox/CSS Grid rather than utility classes, keeping the JSX clean and domain-focused.

## 5. Domain Logic: Preference Data (RLHF)

The underlying purpose of the dashboard is to collect data that can be used to train Reward Models.
- The `export_preference_pairs` endpoint takes the human rankings and recursively pairs combinations.
- E.g., if Model A > Model B > Model C: It generates pairs `(A,B)`, `(A,C)`, and `(B,C)`.
- This maps identically to the input format required by modern alignment algorithms like **DPO (Direct Preference Optimization)**. 
