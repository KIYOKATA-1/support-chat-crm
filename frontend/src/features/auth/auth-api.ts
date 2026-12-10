const authUrl = "/api/manager/auth";
const managerHeaders = { "X-Manager-Request": "1" };

export type RoleId = 0 | 1;
export type Session = { username: string; roleId: RoleId };

export async function readSession(signal?: AbortSignal): Promise<Session | null> {
  const response = await fetch(`${authUrl}/session`, { cache: "no-store", signal });
  if (response.status === 401 || response.status === 403) return null;
  if (!response.ok) throw new Error("Could not verify session");

  const session: { username?: unknown; role_id?: unknown } = await response.json();
  if (typeof session.username !== "string" || !session.username) return null;

  // Older session responses omitted the manager role.
  const roleId = session.role_id === undefined ? 0 : session.role_id;
  if (roleId !== 0 && roleId !== 1) return null;
  return { username: session.username, roleId };
}

export function signIn(fields: FormData) {
  return fetch(`${authUrl}/login`, {
    method: "POST",
    headers: { ...managerHeaders, "Content-Type": "application/json" },
    body: JSON.stringify({
      username: fields.get("username"),
      password: fields.get("password"),
    }),
  });
}

export function signOut() {
  return fetch(`${authUrl}/logout`, { method: "POST", headers: managerHeaders });
}

