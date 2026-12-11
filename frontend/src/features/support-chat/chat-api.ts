type Conversation = {
  id: number;
  created_at: string;
  product_id: number | null;
  is_primary: boolean;
};

export type Message = {
  id: number;
  conversation_id: number;
  product_id: number | null;
  ticket_id: number | null;
  role: "user" | "assistant" | "manager";
  content: string;
  created_at: string;
};

export type ActiveTicket = { id: number; status: "new" | "in_progress" };
type Chat = { messages: Message[]; active_ticket: ActiveTicket | null };

const conversationsUrl = "/api/conversations";

export class ProductUnavailable extends Error {}

function messagesUrl(id: number) {
  return `${conversationsUrl}/${id}/messages`;
}

export async function listConversations(signal: AbortSignal): Promise<Conversation[]> {
  const response = await fetch(conversationsUrl, { cache: "no-store", signal });
  if (!response.ok) throw new Error("Conversation list request failed");
  return response.json();
}

export async function createConversation(signal: AbortSignal): Promise<Conversation> {
  const response = await fetch(conversationsUrl, {
    method: "POST",
    signal,
  });
  if (!response.ok) throw new Error("Conversation request failed");
  return response.json();
}

export async function readChat(id: number, signal: AbortSignal): Promise<Chat | null> {
  const response = await fetch(`${conversationsUrl}/${id}/chat`, { cache: "no-store", signal });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error("History request failed");
  return response.json();
}

export async function postMessage(
  id: number, content: string, productId: number | null, signal: AbortSignal,
  action: "message" | "handoff" = "message",
): Promise<Message[] | null> {
  const response = await fetch(messagesUrl(id), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content, product_id: productId, action }),
    signal,
  });
  if (response.status === 404) {
    const error = await response.json();
    if (error.detail === "Product not found") {
      throw new ProductUnavailable("Мотоцикл больше недоступен. Сбросьте выбор или выберите другую модель.");
    }
    return null;
  }
  if (!response.ok) throw new Error("Message request failed");
  return response.json();
}
