import { useEffect, useRef } from "react";
import type { Message } from "../../chat-api";
import styles from "./message-list.module.scss";

const timeFormat = new Intl.DateTimeFormat("ru", { timeStyle: "short" });
const senderLabels = { user: "Вы", assistant: "Бот поддержки", manager: "Менеджер" };

type Props = {
  messages: Message[];
  visible: boolean;
  loading: boolean;
  historyFailed: boolean;
  retryHistory: () => void;
};

export function MessageList({ messages, visible, loading, historyFailed, retryHistory }: Props) {
  const history = useRef<HTMLElement>(null);

  useEffect(() => {
    if (visible && history.current)
      history.current.scrollTop = history.current.scrollHeight;
  }, [messages, visible]);

  return (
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
                  {senderLabels[message.role]}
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
  );
}
