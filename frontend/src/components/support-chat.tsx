"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import styles from "./support-chat.module.scss";

type Conversation = {
  id: number;
  created_at: string;
};

type Message = {
  id: number;
  conversation_id: number;
  role: "user" | "assistant";
  content: string;
  created_at: string;
};

const apiUrl = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");
const timeFormat = new Intl.DateTimeFormat("ru", { timeStyle: "short" });
const maxLength = 2000;

function messagesUrl(id: number) {
  return `${apiUrl}/conversations/${id}/messages`;
}

type Props = {
  storageKey: string;
  visible: boolean;
  onClose: () => void;
};

export default function SupportChat({ storageKey, visible, onClose }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(true);
  const [historyFailed, setHistoryFailed] = useState(false);
  const [historyAttempt, setHistoryAttempt] = useState(0);
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState("");
  const conversationId = useRef<number | null>(null);
  const sendInProgress = useRef(false);
  const history = useRef<HTMLElement>(null);
  const content = draft.trim();
  const tooLong = Array.from(content).length > maxLength;

  useEffect(() => {
    const controller = new AbortController();

    async function restoreHistory() {
      try {
        const id = Number(localStorage.getItem(storageKey));
        if (!Number.isSafeInteger(id) || id <= 0) return;

        conversationId.current = id;
        const response = await fetch(messagesUrl(id), {
          cache: "no-store",
          signal: controller.signal,
        });
        if (controller.signal.aborted) return;
        if (response.status === 404) {
          localStorage.removeItem(storageKey);
          conversationId.current = null;
          setMessages([]);
          return;
        }
        if (!response.ok) throw new Error("History request failed");

        const restored: Message[] = await response.json();
        if (!controller.signal.aborted) setMessages(restored);
      } catch {
        if (!controller.signal.aborted) setHistoryFailed(true);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void restoreHistory();
    return () => controller.abort();
  }, [historyAttempt, storageKey]);

  useEffect(() => {
    if (visible && history.current)
      history.current.scrollTop = history.current.scrollHeight;
  }, [messages, visible]);

  function retryHistory() {
    setHistoryFailed(false);
    setLoading(true);
    setHistoryAttempt((attempt) => attempt + 1);
  }

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (
      loading ||
      historyFailed ||
      sendInProgress.current ||
      !content ||
      tooLong
    )
      return;

    sendInProgress.current = true;
    setSending(true);
    setSendError("");

    try {
      let id = conversationId.current;
      if (id === null) {
        const response = await fetch(`${apiUrl}/conversations`, {
          method: "POST",
        });
        if (!response.ok) throw new Error("Conversation request failed");

        const conversation: Conversation = await response.json();
        id = conversation.id;
        conversationId.current = id;
        localStorage.setItem(storageKey, String(id));
      }

      const response = await fetch(messagesUrl(id), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      if (response.status === 404) {
        localStorage.removeItem(storageKey);
        conversationId.current = null;
        setMessages([]);
        setSendError(
          "Диалог больше недоступен. Повторите отправку, чтобы начать новый.",
        );
        return;
      }
      if (!response.ok) throw new Error("Message request failed");

      const received: Message[] = await response.json();
      setMessages((current) => [...current, ...received]);
      setDraft("");
    } catch {
      setSendError("Не удалось отправить сообщение. Попробуйте ещё раз.");
    } finally {
      sendInProgress.current = false;
      setSending(false);
    }
  }

  return (
    <div className={styles.chat}>
      <header className={styles.header}>
        <h2>Чат поддержки</h2>
        <button type="button" className={styles.close} onClick={onClose} aria-label="Закрыть чат">
          ×
        </button>
      </header>

      <section
        ref={history}
        className={styles.history}
        aria-label="История сообщений"
        tabIndex={0}
      >
        {loading ? (
          <p className={styles.empty} role="status">
            Загружаем историю…
          </p>
        ) : historyFailed ? (
          <div className={styles.empty}>
            <p role="alert">Не удалось загрузить историю.</p>
            <button
              className={styles.retry}
              type="button"
              onClick={retryHistory}
            >
              Повторить
            </button>
          </div>
        ) : messages.length === 0 ? (
          <p className={styles.empty}>
            Напишите сообщение, чтобы начать диалог.
          </p>
        ) : (
          <ol className={styles.messages} aria-live="polite">
            {messages.map((message) => (
              <li
                key={message.id}
                className={
                  message.role === "user" ? styles.user : styles.assistant
                }
              >
                <div className={styles.meta}>
                  <span>
                    {message.role === "user" ? "Вы" : "Бот поддержки"}
                  </span>
                  <time dateTime={message.created_at}>
                    {timeFormat.format(new Date(message.created_at))}
                  </time>
                </div>
                <p>{message.content}</p>
              </li>
            ))}
          </ol>
        )}
      </section>

      <form className={styles.composer} onSubmit={sendMessage}>
        <label htmlFor="message">Сообщение</label>
        <div className={styles.controls}>
          <textarea
            id="message"
            rows={2}
            placeholder="Введите сообщение"
            value={draft}
            readOnly={sending}
            aria-invalid={tooLong}
            aria-describedby={
              tooLong || sendError ? "message-error" : undefined
            }
            onChange={(event) => setDraft(event.target.value)}
          />
          <button
            className={styles.send}
            disabled={
              loading || historyFailed || sending || !content || tooLong
            }
          >
            {sending ? "Отправляем…" : "Отправить"}
          </button>
        </div>
        {(tooLong || sendError) && (
          <p id="message-error" className={styles.error} role="alert">
            {tooLong ? "Не больше 2000 символов." : sendError}
          </p>
        )}
      </form>
    </div>
  );
}
