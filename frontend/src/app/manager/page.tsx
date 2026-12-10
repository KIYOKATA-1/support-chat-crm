"use client";

import { Cabinet } from "@/features/auth/components/cabinet/cabinet";
import { TicketInbox } from "@/features/tickets/components/ticket-inbox/ticket-inbox";

export default function ManagerPage() {
  return (
    <Cabinet roleId={0} title="Кабинет менеджера">
      {({ username }) => <TicketInbox key={username} />}
    </Cabinet>
  );
}
