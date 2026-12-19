"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { words } from "@/lib/render";

type Message = { from: "you" | "bot"; text: string; fields?: string[] };

export default function Chat({ productId, name }: { productId: string; name: string }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const log = useRef<HTMLDivElement>(null);

  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [messages, busy]);

  async function send(e: FormEvent) {
    e.preventDefault();
    const text = question.trim();
    if (!text || busy) return;
    setQuestion("");
    setBusy(true);
    setMessages((m) => [...m, { from: "you", text }]);
    let reply: Message;
    try {
      const r = await api<{ answer: string; fields: string[] }>(`/products/${productId}/chat`, { body: { question: text } });
      reply = { from: "bot", text: r.answer, fields: r.fields };
    } catch (err) {
      reply = { from: "bot", text: (err as ApiError).message };
    }
    setMessages((m) => [...m, reply]);
    setBusy(false);
  }

  return (
    <aside className="chat" aria-label="Product questions">
      <h2>Ask about {name}</h2>
      <p className="muted">Answers come only from this product&apos;s data.</p>
      <div className="chat-log" ref={log} aria-live="polite">
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.from}`}>
            {m.text}
            {!!m.fields?.length && <small>From: {m.fields.map(words).join(", ")}</small>}
          </div>
        ))}
        {busy && <div className="msg bot muted">Checking the product data…</div>}
      </div>
      <form onSubmit={send}>
        <input value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500}
          aria-label="Your question" placeholder="How much does it weigh?" />
        <button disabled={busy || !question.trim()}>Ask</button>
      </form>
    </aside>
  );
}
