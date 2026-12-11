# 🎓 College Assistant (ConditionalAI)

An AI assistant that answers student questions about **academics and fees**, using the college's own documents. A **LangGraph** workflow reads each question, routes it to the right knowledge source (academics handbook or fee structure), and generates an answer grounded in that document.

🔗 **Live Demo:** [add your deployed link here]
🎬 **Demo Video:** [add a YouTube/Loom link here]

---

## ✨ Features

- 🧭 **Conditional routing**: a LangGraph graph decides whether a question is about academics, fees, or something else, then follows the matching path
- 📄 **Document-grounded answers** from two PDFs: the academics handbook and the fee structure
- 🎯 **Programme-aware**: answers can be tailored to the student's programme (for example BCA)
- 🌐 **Web UI** (HTML, CSS, JavaScript) served by the same backend
- ⚡ **FastAPI backend** with a single chat endpoint that returns the answer and the route taken

---

## 🏗️ Architecture

```
Student question + programme (Web UI)
            │
            ▼
   FastAPI  POST /api/chat   (server.py)
            │
            ▼
   LangGraph workflow        (college_assistant.py)
            │
     ┌──────┴───────┐
     ▼              ▼
 Academics path   Fees path      ← conditional routing
 (handbook PDF)   (fee PDF)
     │              │
     └──────┬───────┘
            ▼
   LLM generates grounded answer
            │
            ▼
   JSON { answer, route } → shown in the UI
```

> Adjust the branch names to match the nodes in your `college_assistant.py`.

---

## 🛠️ Tech Stack

| Layer     | Technology                                        |
| --------- | ------------------------------------------------- |
| Language  | Python 3.10+                                      |
| Backend   | FastAPI, Uvicorn                                  |
| Workflow  | LangGraph, LangChain                              |
| LLM       | Groq _(update the model name to match your code)_ |
| Documents | PDF (academics handbook, fee structure)           |
| Frontend  | HTML, CSS, vanilla JavaScript                     |

---

## 📁 Project Structure

```
ConditionalAI/
├── server.py                 # FastAPI app: serves the UI and /api/chat
├── college_assistant.py      # LangGraph graph: routing and answering
├── academics_handbook.pdf    # Knowledge source: academics
├── fee_structure.pdf         # Knowledge source: fees
├── static/
│   ├── index.html            # Web UI
│   ├── app.js                # Frontend logic
│   └── style.css             # Styling
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or higher
- A Groq API key

### 1. Clone the repository

```bash
git clone https://github.com/HarshithViswanath/ConditionalAI.git
cd ConditionalAI
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and add your key:

```bash
cp .env.example .env
```

```env
GROQ_API_KEY=your_key_here
```

> **Never commit your `.env` file.**

### 5. Run the app

```bash
uvicorn server:app --reload
```

Open **http://127.0.0.1:8000** in your browser.

---

## 🔌 API

### `POST /api/chat`

**Request**

```json
{
  "programme": "BCA",
  "message": "What is the attendance requirement?"
}
```

**Response**

```json
{
  "answer": "...",
  "route": "academics"
}
```

| Field       | Description                                         |
| ----------- | --------------------------------------------------- |
| `programme` | The student's programme (defaults to `BCA`)         |
| `message`   | The question (an empty message returns a 400 error) |
| `answer`    | The generated answer                                |
| `route`     | Which path the graph took to answer                 |

---

## 💡 How It Works

1. The two PDFs are loaded and the graph is built **once at startup**.
2. The student sends a question with their programme.
3. A routing node classifies the question and sends it down the academics or fees path.
4. The chosen path retrieves relevant content from its document.
5. The LLM answers using only that content, so answers stay tied to official documents.
6. The API returns the answer and the route used.

---

## ⚙️ Design Decisions

- **Why LangGraph?** Explicit routing makes the flow easy to trace and debug, compared with one large prompt. _(Add your own reasoning.)_
- **Why separate document paths?** Fees and academics are different documents with different question styles, so each path stays focused. _(Edit to match your design.)_
- **Model choice:** _(Add which model you used and why.)_

---

## ☁️ Deployment

Deployed on **Render** as a Python web service.

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn server:app --host 0.0.0.0 --port $PORT`
- **Environment variables:** `GROQ_API_KEY` and `PYTHON_VERSION=3.12.3`

---

## 🗺️ Roadmap

- [ ] Source citations (page numbers from the PDFs)
- [ ] Support more programmes and documents
- [ ] Chat history
- [ ] Admin upload for updated documents

---

## 📄 License

This project is licensed under the MIT License.

---

## 👤 Author

**Harshith Viswanath**

- GitHub: [@HarshithViswanath](https://github.com/HarshithViswanath)
- LinkedIn: https://www.linkedin.com/in/harshith-v-2a81032b3
