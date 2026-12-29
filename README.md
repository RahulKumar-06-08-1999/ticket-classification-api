# Ticket Classification API

An intelligent customer support ticket classification system that automatically analyzes incoming support emails and predicts the appropriate **department**, **priority level**, **service type**, and **suggested solution**.

Built with **FastAPI** for the backend and **Ollama** (running Phi-3 or other LLMs) for AI-powered inference.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [Technology Stack](#technology-stack)
- [Installation](#installation)
- [Usage](#usage)
- [API Endpoints](#api-endpoints)
- [Example Request](#example-request)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Overview

This project automates the triage of customer support tickets submitted via Microsoft Outlook email (`.msg` files). Instead of manually reading and routing each ticket, the system:

1. **Parses** the email to extract subject and body content
2. **Cleans** the text by removing signatures, URLs, and noise
3. **Classifies** the ticket using a local LLM (via Ollama) into:
   - **Department** (e.g., IT Support, Billing and Payments, Human Resources)
   - **Priority** (high, medium, low)
   - **Service Type** (e.g., Technical Assistance, Refund Request, Account Support)
   - **Suggested Solution** (a concise next-step recommendation)

### Why This Is Useful

| Problem | Solution |
|---------|----------|
| Manual ticket routing is slow | Automatic classification in seconds |
| Inconsistent prioritization | AI-driven urgency assessment |
| High volume of repetitive tickets | Scalable, automated processing |
| Requires domain knowledge | LLM understands context and semantics |

---

## Key Features

- **Email Parsing**: Extracts content from Microsoft Outlook `.msg` files using `extract-msg`
- **Text Preprocessing**: Removes signatures, URLs, phone numbers, and special characters
- **Multi-Label Classification**: Predicts department, priority, service, and solution simultaneously
- **Async Processing**: Uses `asyncio` to run predictions concurrently for faster responses
- **Local LLM Inference**: Runs entirely offline using Ollama (no external API costs)
- **Department-Aware**: Dynamically reads department folders from the `data/` directory
- **Validation**: Ensures predictions match valid options; falls back gracefully for unknowns
- **CORS Enabled**: Ready for frontend integration (default: `localhost:5173`)

---

## How It Works

### Pipeline Flow

```
┌─────────────────┐
│  Upload .msg    │
│     File        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Parse Email   │──► Extract subject + body
│  (extract-msg)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Clean Text    │──► Remove signatures, URLs, noise
│  (msg_utils.py) │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│         Ollama LLM (Phi-3)              │
│  ┌──────────────┐  ┌─────────────────┐  │
│  │  Department  │  │    Priority     │  │
│  └──────────────┘  └─────────────────┘  │
│  ┌──────────────┐  ┌─────────────────┐  │
│  │   Service    │  │    Solution     │  │
│  └──────────────┘  └─────────────────┘  │
└─────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│  Return JSON    │
│   Response      │
└─────────────────┘
```

### Prediction Process

1. **Prompt Creation**: A task-specific prompt is generated with:
   - Instruction (what to classify)
   - Valid options (e.g., department names)
   - Few-shot examples
   - The ticket text

2. **LLM Inference**: Ollama generates a prediction using the Phi-3 model

3. **Output Cleaning**: The raw output is validated against known options and normalized

4. **Fallback Logic**: 
   - Unknown departments → "Other"
   - Unknown priorities → "medium"
   - IT-related keywords in "Other" tickets → reclassified to "IT Support"

---

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Backend Framework** | FastAPI 0.115 | High-performance async API |
| **ASGI Server** | Uvicorn 0.34 | Lightweight ASGI server |
| **LLM Runtime** | Ollama 0.4.8 | Local LLM inference |
| **LLM Model** | Phi-3 (or TinyLlama, Llama2) | Text classification |
| **Email Parsing** | extract-msg 0.54 | Parse Outlook .msg files |
| **Text Processing** | regex, BeautifulSoup | Clean and normalize text |
| **Async Runtime** | asyncio | Concurrent predictions |
| **Data Handling** | pandas, numpy | (Optional) Data processing |

### Key Dependencies

```
fastapi>=0.115
uvicorn>=0.34
ollama>=0.4.8
extract-msg>=0.54
python-multipart>=0.0.20
pydantic>=2.11
```

---

## Installation

### Prerequisites

- **Python 3.8+**
- **Ollama** installed and running
- **Git** (for cloning)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/ticketClassification.git
cd ticketClassification
```

### Step 2: Create a Virtual Environment

```bash
# Windows
python -m venv myenv
myenv\Scripts\activate

# macOS/Linux
python3 -m venv myenv
source myenv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Install and Configure Ollama

1. **Download Ollama**: Visit [https://ollama.ai/download](https://ollama.ai/download)

2. **Pull a Model** (choose based on your system resources):

```bash
# Lightweight (recommended for most systems)
ollama pull tinyllama

# Medium-sized
ollama pull llama2

# Larger, more capable (requires 8GB+ RAM)
ollama pull phi3
```

3. **Start Ollama Service**:

```bash
ollama serve
```

---

## Usage

### Start the API Server

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Access the API

- **Base URL**: http://127.0.0.1:8000
- **Interactive Docs**: http://127.0.0.1:8000/docs (Swagger UI)
- **Alternative Docs**: http://127.0.0.1:8000/redoc (ReDoc)

### Test the Welcome Endpoint

```bash
curl http://127.0.0.1:8000
```

---

## API Endpoints

### `GET /`

Returns a welcome message.

**Response**:
```json
{
  "message": "Welcome to the MSG File Classification API!"
}
```

### `POST /process-msg-file`

Upload and process a `.msg` file.

**Request**:
- **Content-Type**: `multipart/form-data`
- **Body**: `file` (UploadFile, required)

**Response**:
```json
{
  "department": "IT Support",
  "priority": "high",
  "service": "Technical Assistance",
  "solution": "Escalate to IT for immediate troubleshooting."
}
```

**Error Responses**:

| Status Code | Description |
|-------------|-------------|
| `400` | Invalid or unsupported .msg file format |
| `500` | Server error (e.g., Ollama inference failed) |

---

## Example Request

### Using cURL

```bash
curl -X POST http://127.0.0.1:8000/process-msg-file \
  -H "Content-Type: multipart/form-data" \
  -F "file=@path/to/your/ticket.msg"
```

### Using Python

```python
import requests

url = "http://127.0.0.1:8000/process-msg-file"
files = {"file": open("sample_ticket.msg", "rb")}
response = requests.post(url, files=files)

print(response.json())
# Output:
# {
#   "department": "IT Support",
#   "priority": "high",
#   "service": "Technical Assistance",
#   "solution": "Escalate to IT for immediate troubleshooting."
# }
```

### Using Swagger UI

1. Navigate to http://127.0.0.1:8000/docs
2. Click on `POST /process-msg-file`
3. Click "Try it out"
4. Upload a `.msg` file
5. Click "Execute"

---

## Project Structure

```
ticketClassification/
├── main.py                     # FastAPI application entry point
├── utils/
│   └── msg_utils.py            # Email parsing, text cleaning, LLM inference
├── data/                       # Training/reference data organized by department
│   ├── IT Support/
│   ├── Billing and Payments/
│   ├── Human Resources/
│   ├── Customer Service/
│   └── General Inquiry/
├── requirements.txt            # Python dependencies
├── README.md                   # This file
└── .gitignore                  # Git ignore rules
```

### Data Directory

The `data/` folder contains sample `.msg` files organized by department. The API dynamically reads department names from this directory structure.

---

## Configuration

### CORS Settings

Edit the `origins` list in `main.py` to allow your frontend:

```python
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    # Add your frontend URL here
]
```

### Model Selection

Change the model in `utils/msg_utils.py:99`:

```python
response = ollama.generate(model='phi3', prompt=prompt)
# Change 'phi3' to 'tinyllama' or 'llama2' as needed
```

### Priority Levels

Edit `get_priorities()` in `utils/msg_utils.py`:

```python
def get_priorities() -> List[str]:
    return ["high", "medium", "low"]
    # Add custom levels like "critical" or "urgent"
```

### Service Types

Edit `get_services()` in `utils/msg_utils.py` to add custom service categories.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `Ollama inference failed` | Ensure Ollama is running: `ollama serve` |
| `Port 8000 already in use` | Change port: `uvicorn main:app --port 8001` |
| `Model not found` | Pull the model: `ollama pull phi3` |
| `Memory error` | Use a smaller model: `ollama pull tinyllama` |
| `Invalid .msg file` | Ensure file is a valid Outlook message format |
| `Slow predictions` | Use a smaller model or increase system RAM |

---

## License

This project is licensed under the MIT License.

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -am 'Add new feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Submit a pull request

---

## Author

Built for automated support ticket classification using local LLMs.

---

## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [Ollama](https://ollama.ai/) - Local LLM runtime
- [extract-msg](https://github.com/mattgwwalker/msg-extractor) - Outlook message parser

[More Python and AI projects by Rahul Kumar](https://github.com/RahulKumar-06-08-1999#trace-an-api-request)
