"use client";

import Cabinet from "@/components/cabinet";
import ChatWidget from "@/components/chat-widget";

export default function ClientPage() {
  return (
    <Cabinet roleId={1} title="Кабинет клиента">
      {({ username }) => <ChatWidget key={username} username={username} />}
    </Cabinet>
  );
}
