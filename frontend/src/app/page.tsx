"use client";

import { useRouter } from "next/navigation";
import InitForm from "@/components/InitForm";

export default function HomePage() {
  const router = useRouter();

  return (
    <main style={{ padding: 24 }}>
      <h1 style={{ marginBottom: 16 }}>Démarrer</h1>

      <InitForm
        onSessionCreated={(sessionId) => {
          router.push(`/session/${sessionId}`);
        }}
      />
    </main>
  );
}
