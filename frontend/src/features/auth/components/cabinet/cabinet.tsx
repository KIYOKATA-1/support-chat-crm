"use client";

import type { ReactNode } from "react";
import type { RoleId, Session } from "../../auth-api";
import { useCabinetSession } from "../../hooks/use-cabinet-session";
import { AuthCard, SessionLoading } from "../auth-card/auth-card";

type Props = {
  title: string;
  roleId: RoleId;
  wide?: boolean;
  children?: (session: Session) => ReactNode;
};

export function Cabinet({ title, roleId, wide, children }: Props) {
  const { session, busy, error, logout } = useCabinetSession(roleId);

  if (!session) return <SessionLoading />;

  return (
    <AuthCard headingId="cabinet-heading" title={title} error={error} wide={wide} extra={children?.(session)}>
      <p>Вы вошли как <strong>{session.username}</strong>.</p>
      <button type="button" onClick={logout} disabled={busy}>
        {busy ? "Выходим…" : "Выйти"}
      </button>
    </AuthCard>
  );
}
