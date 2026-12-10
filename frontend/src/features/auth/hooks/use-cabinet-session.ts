import { useEffect, useState } from "react";
import { readSession, signOut, type RoleId, type Session } from "../auth-api";
import { announceSessionChange, cabinetPath, openSessionChannel } from "../session-navigation";

export function useCabinetSession(roleId: RoleId) {
  const [session, setSession] = useState<Session | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    const channel = openSessionChannel();

    function reload() {
      window.location.reload();
    }

    function restorePage(event: PageTransitionEvent) {
      if (event.persisted) reload();
    }

    async function verifySession() {
      try {
        const current = await readSession(controller.signal);
        if (controller.signal.aborted) return;

        if (!current) {
          window.location.replace("/login");
        } else if (current.roleId !== roleId) {
          window.location.replace(cabinetPath(current.roleId));
        } else {
          setSession(current);
        }
      } catch {
        if (!controller.signal.aborted) window.location.replace("/login");
      }
    }

    channel?.addEventListener("message", reload);
    window.addEventListener("pageshow", restorePage);
    void verifySession();
    return () => {
      controller.abort();
      channel?.close();
      window.removeEventListener("pageshow", restorePage);
    };
  }, [roleId]);

  async function logout() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const response = await signOut();
      if (!response.ok && response.status !== 401) throw new Error("Sign-out failed");
      setSession(null);
      announceSessionChange();
      window.location.replace("/login");
    } catch {
      setError("Не удалось выйти. Попробуйте ещё раз.");
      setBusy(false);
    }
  }

  return { session, busy, error, logout };
}
