import type { Message } from "../support-chat/chat-api";

const ticketsUrl = "/api/manager/tickets";

export type Ticket = {
  id: number;
  request_text: string;
  conversation_id: number;
  status: "new" | "in_progress" | "closed";
};

export type TicketDetail = Ticket & {
  client: { id: number; username: string } | null;
  product: { id: number; sku: string; name: string } | null;
  messages: Message[];
};

export async function listTickets(signal: AbortSignal): Promise<Ticket[]> {
  const response = await fetch(ticketsUrl, { cache: "no-store", signal });
  if (!response.ok) throw new Error("Ticket list request failed");
  return response.json();
}

export async function readTicket(id: number, signal: AbortSignal): Promise<TicketDetail> {
  const response = await fetch(`${ticketsUrl}/${id}`, { cache: "no-store", signal });
  if (!response.ok) throw new Error("Ticket request failed");
  return response.json();
}
async function updateTicket(id: number, path: "messages" | "close", content?: string): Promise<TicketDetail> {
  const response = await fetch(`${ticketsUrl}/${id}/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Manager-Request": "1" },
    body: content === undefined ? undefined : JSON.stringify({ content }),
  });
  if (response.status === 409) throw new Error("Заявка уже закрыта.");
  if (!response.ok) {
    throw new Error(path === "messages" ? "Не удалось отправить ответ." : "Не удалось закрыть заявку.");
  }
  return response.json();
}

export function sendTicketReply(id: number, content: string) {
  return updateTicket(id, "messages", content);
}

export function closeTicket(id: number) {
  return updateTicket(id, "close");
}
