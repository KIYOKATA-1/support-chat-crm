import { useRef, type FormEventHandler } from "react";
import styles from "./message-composer.module.scss";

type Props = {
  draft: string;
  setDraft: (draft: string) => void;
  sending: boolean;
  tooLong: boolean;
  blocked: boolean;
  sendError: string;
  sendMessage: FormEventHandler<HTMLFormElement>;
  hasSelectedProduct: boolean;
};

export function MessageComposer({
  draft, setDraft, sending, tooLong, blocked, sendError, sendMessage, hasSelectedProduct,
}: Props) {
  const input = useRef<HTMLTextAreaElement>(null);
  const suggestions = [
    { label: "Подобрать по бюджету", text: "Подбери мотоцикл до 2,5 млн ₸." },
    {
      label: "Сравнить модели",
      text: hasSelectedProduct
        ? "Сравни выбранный мотоцикл с Avenue 400."
        : "Сравни Street 250 с Avenue 400.",
    },
    { label: "Узнать условия покупки", text: "Сколько стоит доставка?" },
  ];

  return (
    <form className={styles.composer} onSubmit={sendMessage}>
      <div className={styles.suggestions} role="group" aria-label="Подсказки для сообщения">
        {suggestions.map(({ label, text }) => (
          <button
            key={label}
            type="button"
            disabled={sending}
            onClick={() => {
              setDraft(text);
              input.current?.focus();
            }}
          >
            {label}
          </button>
        ))}
      </div>
      <label htmlFor="message">Сообщение</label>
      <div className={styles.controls}>
        <textarea
          ref={input}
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
