import type { FormEventHandler } from "react";
import styles from "./message-composer.module.scss";

type Props = {
  draft: string;
  setDraft: (draft: string) => void;
  sending: boolean;
  tooLong: boolean;
  blocked: boolean;
  sendError: string;
  sendMessage: FormEventHandler<HTMLFormElement>;
  sendQuickMessage: (text: string) => void;
  requestManager: () => void;
  quickDisabled: boolean;
  hasActiveTicket: boolean;
};

const suggestions = [
  { label: "Доставка", text: "Какие есть варианты доставки?" },
  { label: "Оплата", text: "Какие способы оплаты доступны?" },
];

export function MessageComposer({
  draft, setDraft, sending, tooLong, blocked, sendError, sendMessage,
  sendQuickMessage, requestManager, quickDisabled, hasActiveTicket,
}: Props) {
  return (
    <form className={styles.composer} onSubmit={sendMessage}>
      <div className={styles.suggestions} role="group" aria-label="Подсказки для сообщения">
        {!hasActiveTicket && suggestions.map(({ label, text }) => (
          <button
            key={label}
            type="button"
            disabled={sending || quickDisabled}
            onClick={() => sendQuickMessage(text)}
          >
            {label}
          </button>
        ))}
        <button
          type="button"
          disabled={sending || quickDisabled}
          onClick={hasActiveTicket ? () => sendQuickMessage("Какой статус моей заявки?") : requestManager}
        >
          {hasActiveTicket ? "Статус заявки" : "Позвать менеджера"}
        </button>
      </div>
      <label htmlFor="message">Сообщение</label>
      <div className={styles.controls}>
        <textarea
          id="message"
          rows={2}
          placeholder={hasActiveTicket ? "Напишите уточнение для менеджера" : "Введите сообщение"}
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
          disabled={blocked || sending}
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
  );
}
