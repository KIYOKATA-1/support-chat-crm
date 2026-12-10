"use client";

import { Cabinet } from "@/features/auth/components/cabinet/cabinet";
import { ClientList } from "@/features/client-management/client-list/client-list";

export default function ManagerUsersPage() {
  return (
    <Cabinet roleId={0} title="Клиенты">
      {({ username }) => <ClientList key={username} />}
    </Cabinet>
  );
}
