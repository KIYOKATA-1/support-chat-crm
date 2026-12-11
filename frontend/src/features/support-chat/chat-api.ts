type Conversation = {
  id: number;
  created_at: string;
  product_id: number | null;
};

export type Message = {
  id: number;
  conversation_id: number;
  role: "user" | "assistant" | "manager";
  content: string;
  created_at: string;
};

const conversationsUrl = "/api/conversations";

function messagesUrl(id: number) {
  return `${conversationsUrl}/${id}/messages`;
}

export async function listConversations(signal: AbortSignal): Promise<Conversation[]> {
  const response = await fetch(conversationsUrl, { cache: "no-store", signal });
  if (!response.ok) throw new Error("Conversation list request failed");
  return response.json();
}

export async function createConversation(
  productId: number | null, signal: AbortSignal,
): Promise<Conversation> {
  const response = await fetch(conversationsUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_id: productId }),
    signal,
  });
  if (!response.ok) throw new Error("Conversation request failed");
  return response.json();
}

export async function readMessages(id: number, signal: AbortSignal): Promise<Message[] | null> {
  const response = await fetch(messagesUrl(id), { cache: "no-store", signal });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error("History request failed");
  return response.json();
}

export async function postMessage(
  id: number, content: string, signal: AbortSignal,
): Promise<Message[] | null> {
  const response = await fetch(messagesUrl(id), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content }),
    signal,
  });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error("Message request failed");
  return response.json();
}
