import { useSupportChat } from "../../hooks/use-support-chat";
import { MessageList } from "../message-list/message-list";
import { MessageComposer } from "../message-composer/message-composer";
import styles from "./chat-panel.module.scss";

type Props = {
  storageKey: string;
  visible: boolean;
  onClose: () => void;
};

export function ChatPanel({ storageKey, visible, onClose }: Props) {
  const { messages, loading, historyFailed, retryHistory, ...composer } =
    useSupportChat(storageKey);

  return (
    <div className={styles.chat}>
      <header className={styles.header}>
        <h2>Чат поддержки</h2>
        <button type="button" className={styles.close} onClick={onClose} aria-label="Закрыть чат">
          ×
        </button>
      </header>

      <MessageList
        messages={messages}
        visible={visible}
        loading={loading}
        historyFailed={historyFailed}
        retryHistory={retryHistory}
      />
      <MessageComposer {...composer} />
    </div>
  );
}
