const ticketsUrl = "/api/manager/tickets";

export type Ticket = {
  id: number;
  request_text: string;
  conversation_id: number;
  status: "new" | "in_progress" | "closed";
};

export type TicketDetail = Ticket & {
  product: { id: number; sku: string; name: string } | null;
  messages: { id: number; role: "user" | "assistant"; content: string }[];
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
