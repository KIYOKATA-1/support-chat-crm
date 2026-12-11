"use client";

import { Cabinet } from "@/features/auth/components/cabinet/cabinet";
import { MotorcycleCatalog } from "@/features/catalog/motorcycle-catalog";

export default function ClientPage() {
  return (
    <Cabinet roleId={1} title="Кабинет клиента" wide>
      {({ username }) => <MotorcycleCatalog key={username} username={username} />}
    </Cabinet>
  );
}
