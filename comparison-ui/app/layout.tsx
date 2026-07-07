import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "chatbot_lab — RAG 비교 실험실",
  description: "같은 질문을 4명의 챗봇 친구에게 — Plain / Basic RAG / LangChain / LangGraph 비교",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
