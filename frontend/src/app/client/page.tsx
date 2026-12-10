"use client";

import { Cabinet } from "@/features/auth/components/cabinet/cabinet";
import { ChatWidget } from "@/features/support-chat/components/chat-widget/chat-widget";

export default function ClientPage() {
  return (
    <Cabinet roleId={1} title="Кабинет клиента">
      {({ username }) => <ChatWidget key={username} username={username} />}
    </Cabinet>
  );
}
