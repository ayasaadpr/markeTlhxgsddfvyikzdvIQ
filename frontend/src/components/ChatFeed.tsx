"use client";

export type FeedItem = { role: "assistant" | "user"; text: string };

export default function ChatFeed({ items }: { items: FeedItem[] }) {
  return (
    <div style={{ padding: 16 }}>
      {items.map((m, i) => (
        <div key={i} style={{ marginBottom: 10 }}>
          <div style={{ fontWeight: 700, fontSize: 12, opacity: 0.7 }}>{m.role === "assistant" ? "MarketIQ" : "Vous"}</div>
          <div style={{ padding: 10, border: "1px solid #eee", borderRadius: 10 }}>{m.text}</div>
        </div>
      ))}
    </div>
  );
}
