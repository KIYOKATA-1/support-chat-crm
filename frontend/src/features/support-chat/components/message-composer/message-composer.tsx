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
};

export function MessageComposer({
  draft, setDraft, sending, tooLong, blocked, sendError, sendMessage,
}: Props) {
  return (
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
