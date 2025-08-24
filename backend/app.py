import os
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory
from dotenv import load_dotenv

load_dotenv()

# ── Setup Flask
app = Flask(__name__)
CORS(app)  # allow calls from Next.js dev server

# ── Ensure your key is set: export GOOGLE_API_KEY="..."
if not os.getenv("GOOGLE_API_KEY"):
    raise RuntimeError("Missing GOOGLE_API_KEY environment variable")

# ── LLM
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# ── Prompt with history placeholder
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful assistant."),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}")
])

# ── Base runnable
runnable = prompt | llm

# ── Per-session histories
_store: dict[str, ChatMessageHistory] = {}

def get_session_history(session_id: str) -> BaseChatMessageHistory:
    if session_id not in _store:
        _store[session_id] = ChatMessageHistory()
    return _store[session_id]

# ── Wrap with memory
chat_with_history = RunnableWithMessageHistory(
    runnable,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history",
)

# ── Routes

@app.route("/session", methods=["POST"])
def create_session():
    session_id = str(uuid.uuid4())
    _store[session_id] = ChatMessageHistory()
    return jsonify({"session_id": session_id})

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    session_id = data.get("session_id")
    user_input = data.get("message", "")

    if not session_id:
        return jsonify({"error": "session_id is required"}), 400
    if session_id not in _store:
        _store[session_id] = ChatMessageHistory()

    result = chat_with_history.invoke(
        {"input": user_input},
        config={"configurable": {"session_id": session_id}}
    )

    return jsonify({"reply": result.content})

@app.route("/history/<session_id>", methods=["GET"])
def history(session_id: str):
    hist = _store.get(session_id)
    if not hist:
        return jsonify({"messages": []})
    return jsonify({
        "messages": [{"role": m.type, "content": m.content} for m in hist.messages]
    })

@app.route("/reset/<session_id>", methods=["POST"])
def reset(session_id: str):
    if session_id in _store:
        del _store[session_id]
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(port=5000, debug=True)
