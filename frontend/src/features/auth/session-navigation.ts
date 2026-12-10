import type { RoleId } from "./auth-api";

const sessionChannelName = "miracle-session";

export function cabinetPath(roleId: RoleId) {
  return roleId === 0 ? "/manager" : "/client";
}

export function openSessionChannel() {
  return typeof BroadcastChannel === "undefined"
    ? null
    : new BroadcastChannel(sessionChannelName);
}

export function announceSessionChange() {
  const channel = openSessionChannel();
  channel?.postMessage("changed");
  channel?.close();
}
