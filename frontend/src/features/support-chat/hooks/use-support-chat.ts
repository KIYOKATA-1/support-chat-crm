import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  createConversation, listConversations, postMessage, ProductUnavailable, readChat,
  type ActiveTicket, type Message,
} from "../chat-api";

const maxLength = 2000;
const refreshInterval = 2500;

function submillisecond(timestamp: string) {
  return Number(`0.${/\.\d{3}(\d+)/.exec(timestamp)?.[1] ?? "0"}`);
}

function mergeMessages(current: Message[], received: Message[]) {
  const known = new Set(current.map(({ id }) => id));
  const additions = received.filter(({ id }) => !known.has(id));
  if (!additions.length) return current;
  return [...current, ...additions].sort((a, b) =>
    Date.parse(a.created_at) - Date.parse(b.created_at)
    || submillisecond(a.created_at) - submillisecond(b.created_at)
    || a.id - b.id
  );
}

export function useSupportChat(productId: number | null, visible: boolean) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [activeTicket, setActiveTicket] = useState<ActiveTicket | null>(null);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(true);
  const [historyFailed, setHistoryFailed] = useState(false);
  const [historyAttempt, setHistoryAttempt] = useState(0);
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState("");
  const conversationId = useRef<number | null>(null);
  const activeSend = useRef<AbortController | null>(null);
  const sendVersion = useRef(0);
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

        const primary = conversations.find(({ is_primary }) => is_primary);
        const restored = primary ? await readChat(primary.id, controller.signal) : null;
        if (controller.signal.aborted) return;

        conversationId.current = primary && restored !== null ? primary.id : null;
        setMessages(restored?.messages ?? []);
        setActiveTicket(restored?.active_ticket ?? null);
      } catch {
        if (!controller.signal.aborted) setHistoryFailed(true);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void restoreHistory();
    return () => controller.abort();
  }, [historyAttempt]);

  useEffect(() => {
    if (!visible || loading || historyFailed) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;

    async function refresh() {
      const id = conversationId.current;
      const version = sendVersion.current;
      try {
        if (id !== null && !activeSend.current) {
          const chat = await readChat(id, controller.signal);
          if (!controller.signal.aborted && conversationId.current === id && version === sendVersion.current && chat) {
            setMessages((current) => mergeMessages(current, chat.messages));
            setActiveTicket(chat.active_ticket);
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
  }, [visible, loading, historyFailed]);

  function retryHistory() {
    setHistoryFailed(false);
    setLoading(true);
    setHistoryAttempt((attempt) => attempt + 1);
  }

  async function send(text: string, action: "message" | "handoff", clearDraft: boolean) {
    if (loading || historyFailed || activeSend.current) return;

    const controller = new AbortController();
    activeSend.current = controller;
    sendVersion.current += 1;
    setSending(true);
    setSendError("");

    try {
      let id = conversationId.current;
      if (id === null) {
        const conversation = await createConversation(controller.signal);
        if (controller.signal.aborted) return;
        id = conversation.id;
        conversationId.current = id;
      }

      const received = await postMessage(id, text, productId, controller.signal, action);
      if (controller.signal.aborted) return;
      if (received === null) {
        conversationId.current = null;
        setMessages([]);
        setActiveTicket(null);
        setSendError(
          "Диалог больше недоступен. Повторите отправку, чтобы начать новый.",
        );
        return;
      }
      setMessages((current) => mergeMessages(current, received));
      if (clearDraft) setDraft("");
      // The message is already saved even if this refresh fails.
      const chat = await readChat(id, controller.signal).catch(() => null);
      if (chat && !controller.signal.aborted) {
        setMessages((current) => mergeMessages(current, chat.messages));
        setActiveTicket(chat.active_ticket);
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        setSendError(
          error instanceof ProductUnavailable
            ? error.message : "Не удалось отправить сообщение. Попробуйте ещё раз.",
        );
      }
    } finally {
      activeSend.current = null;
      if (!controller.signal.aborted) setSending(false);
    }
  }

  function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!blocked) void send(content, "message", true);
  }

  function sendQuickMessage(text: string) {
    void send(text, "message", false);
  }

  function requestManager() {
    void send("Позовите менеджера, пожалуйста", "handoff", false);
  }

  return {
    messages, activeTicket, loading, historyFailed, retryHistory,
    draft, setDraft, sending, tooLong, blocked, sendError, sendMessage, sendQuickMessage, requestManager,
  };
}
