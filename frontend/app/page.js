"use client"
import { useEffect, useState } from "react";

const API_BASE = "http://127.0.0.1:5000";

export default function Home() {
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]); // {role: 'user'|'assistant', content: string}
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  // Create a new server session on mount
  useEffect(() => {
    startNewChat();
  }, []);

  async function startNewChat() {
    const res = await fetch(`${API_BASE}/session`, { method: "POST" });
    const data = await res.json();
    setSessionId(data.session_id);
    setMessages([]);
  }

  async function sendMessage() {
    if (!input.trim() || !sessionId || busy) return;
    const userMsg = { role: "user", content: input };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    setBusy(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, message: userMsg.content }),
      });
      const data = await res.json();
      const botMsg = { role: "assistant", content: data.reply };
      setMessages((m) => [...m, botMsg]);
    } catch (e) {
      const errMsg = { role: "assistant", content: "Oops, backend error." };
      setMessages((m) => [...m, errMsg]);
    } finally {
      setBusy(false);
    }
  }

  function onKey(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  return (
    <div className="container">
      <div className="header">
        <div>
          <div className="title">Gemini Chat</div>
          <div className="session">{sessionId ? `Session: ${sessionId}` : "Starting..."}</div>
        </div>
        <div className="actions">
          <button className="secondary" onClick={startNewChat}>New Chat</button>
        </div>
      </div>

      <div className="chat">
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role === "user" ? "user" : "bot"}`}>
            {m.content}
          </div>
        ))}
      </div>

      <div className="inputRow">
        <input
          type="text"
          placeholder={busy ? "Thinking..." : "Type a message and press Enter"}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKey}
          disabled={busy || !sessionId}
        />
        <button onClick={sendMessage} disabled={busy || !sessionId}>
          {busy ? "..." : "Send"}
        </button>
      </div>

      <footer>Built with Next.js, Flask, LangChain Runnable + Memory, Gemini</footer>
    </div>
  );
}
