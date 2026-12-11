import { useSupportChat } from "../../hooks/use-support-chat";
import { MessageList } from "../message-list/message-list";
import { MessageComposer } from "../message-composer/message-composer";
import styles from "./chat-panel.module.scss";

type Props = {
  storageKey: string;
  product: { id: number; name: string } | null;
  visible: boolean;
  onClose: () => void;
};

export function ChatPanel({ storageKey, product, visible, onClose }: Props) {
  const { messages, loading, historyFailed, retryHistory, ...composer } =
    useSupportChat(storageKey, product?.id ?? null, visible);

  return (
    <div className={styles.chat}>
      <header className={styles.header}>
        <div>
          <h2>Чат поддержки</h2>
          {product && <p className={styles.context}>Мотоцикл: {product.name}</p>}
        </div>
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
      <MessageComposer {...composer} hasSelectedProduct={product !== null} />
    </div>
  );
}
