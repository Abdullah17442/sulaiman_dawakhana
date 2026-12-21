"use client";

import { useEffect, useRef } from "react";
import type { ChatMessage } from "@/types/api";

function formatTimestamp(value: string): string | null {
  const timestamp = new Date(value);
  if (Number.isNaN(timestamp.getTime())) return null;
  const iso = timestamp.toISOString();
  return `${iso.slice(0, 10)} ${iso.slice(11, 16)} UTC`;
}

export function MessageList({ messages, loading }: { messages: ChatMessage[]; loading?: boolean }) {
  const newestRef = useRef<HTMLElement>(null);
  const newestId = messages.at(-1)?.message_id;

  useEffect(() => {
    newestRef.current?.scrollIntoView?.({ block: "end", behavior: "smooth" });
  }, [newestId]);

  if (loading) {
    return <div className="empty-state" role="status">Loading conversation…</div>;
  }

  if (messages.length === 0) {
    return (
      <div className="empty-state">
        <span className="assistant-avatar" aria-hidden="true">✳</span>
        <strong>What would you like to understand?</strong>
        <span>Ask a health question or share a result you would like explained.</span>
      </div>
    );
  }

  return (
    <div className="message-list" role="log" aria-label="Conversation history" aria-live="polite" aria-relevant="additions text">
      {messages.map((message) => {
        const timestamp = message.message_id === "welcome" ? null : formatTimestamp(message.created_at);
        return (
          <article
            className={`message ${message.role}`}
            key={message.message_id}
            ref={message.message_id === newestId ? newestRef : undefined}
          >
            <span className="message-meta">{message.role === "assistant" ? "Agent" : "You"}</span>
            <p className="message-content">{message.message}</p>
            {timestamp && <time className="message-time" dateTime={message.created_at}>{timestamp}</time>}
          </article>
        );
      })}
    </div>
  );
}
