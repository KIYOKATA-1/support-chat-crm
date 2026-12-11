import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  createConversation, listConversations, postMessage, readMessages, type Message,
} from "../chat-api";

const maxLength = 2000;
const refreshInterval = 2500;

function mergeMessages(current: Message[], received: Message[]) {
  const known = new Set(current.map(({ id }) => id));
  const additions = received.filter(({ id }) => !known.has(id));
  if (!additions.length) return current;
  return [...current, ...additions].sort((a, b) =>
    Date.parse(a.created_at) - Date.parse(b.created_at) || a.id - b.id
  );
}

function readLastConversation(storageKey: string) {
  try {
    return Number(localStorage.getItem(storageKey));
  } catch {
    return null;
  }
}

function rememberConversation(storageKey: string, id: number | null) {
  try {
    if (id === null) localStorage.removeItem(storageKey);
    else localStorage.setItem(storageKey, String(id));
  } catch {
    // The latest conversation can still be restored from the server.
  }
}

export function useSupportChat(storageKey: string, productId: number | null, visible: boolean) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(true);
  const [historyFailed, setHistoryFailed] = useState(false);
  const [historyAttempt, setHistoryAttempt] = useState(0);
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState("");
  const conversationId = useRef<number | null>(null);
  const activeSend = useRef<AbortController | null>(null);
  const content = draft.trim();
  const tooLong = Array.from(content).length > maxLength;
  const blocked = loading || historyFailed || !content || tooLong;

  useEffect(() => () => activeSend.current?.abort(), []);

  useEffect(() => {
    const controller = new AbortController();

    async function restoreHistory() {
      try {
        const conversations = await listConversations(controller.signal);
        if (controller.signal.aborted) return;

        const matching = conversations.filter(({ product_id }) => product_id === productId);
        const remembered = productId === null ? readLastConversation(storageKey) : null;
        const selected = matching.find(({ id }) => id === remembered) ?? matching[0];
        const restored = selected ? await readMessages(selected.id, controller.signal) : null;
        if (controller.signal.aborted) return;

        const id = restored === null ? null : selected.id;
        conversationId.current = id;
        rememberConversation(storageKey, id);
        setMessages(restored ?? []);
      } catch {
        if (!controller.signal.aborted) setHistoryFailed(true);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void restoreHistory();
    return () => controller.abort();
  }, [historyAttempt, productId, storageKey]);

  useEffect(() => {
    if (!visible || loading || historyFailed) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;

    async function refresh() {
      const id = conversationId.current;
      try {
        if (id !== null) {
          const received = await readMessages(id, controller.signal);
          if (!controller.signal.aborted && conversationId.current === id && received) {
            setMessages((current) => mergeMessages(current, received));
          }
        }
      } catch {
        // A transient refresh failure leaves existing messages available.
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(refresh, refreshInterval);
      }
    }

    void refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [visible, loading, historyFailed, productId, storageKey]);

  function retryHistory() {
    setHistoryFailed(false);
    setLoading(true);
    setHistoryAttempt((attempt) => attempt + 1);
  }

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (blocked || activeSend.current) return;

    const controller = new AbortController();
    activeSend.current = controller;
    setSending(true);
    setSendError("");

    try {
      let id = conversationId.current;
      if (id === null) {
        const conversation = await createConversation(productId, controller.signal);
        if (controller.signal.aborted) return;
        id = conversation.id;
        conversationId.current = id;
        rememberConversation(storageKey, id);
      }

      const received = await postMessage(id, content, controller.signal);
      if (controller.signal.aborted) return;
      if (received === null) {
        rememberConversation(storageKey, null);
        conversationId.current = null;
        setMessages([]);
        setSendError(
          "Диалог больше недоступен. Повторите отправку, чтобы начать новый.",
        );
        return;
      }
      setMessages((current) => mergeMessages(current, received));
      setDraft("");
    } catch {
      if (!controller.signal.aborted) {
        setSendError("Не удалось отправить сообщение. Попробуйте ещё раз.");
      }
    } finally {
      activeSend.current = null;
      if (!controller.signal.aborted) setSending(false);
    }
  }

  return {
    messages, loading, historyFailed, retryHistory,
    draft, setDraft, sending, tooLong, blocked, sendError, sendMessage,
  };
}
