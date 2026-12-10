"use client";

import Link from "next/link";
import { Cabinet } from "@/features/auth/components/cabinet/cabinet";
import { TicketInbox } from "@/features/tickets/components/ticket-inbox/ticket-inbox";

export default function ManagerPage() {
  return (
    <Cabinet roleId={0} title="Кабинет менеджера">
      {({ username }) => (
        <>
          <p><Link href="/manager/users">Клиенты</Link></p>
          <TicketInbox key={username} />
        </>
      )}
    </Cabinet>
  );
}
