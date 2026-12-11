import { useSupportChat } from "../../hooks/use-support-chat";
import { MessageList } from "../message-list/message-list";
import { MessageComposer } from "../message-composer/message-composer";
import styles from "./chat-panel.module.scss";

type Props = {
  product: { id: number; name: string } | null;
  visible: boolean;
  onClose: () => void;
  onResetProduct: () => void;
};

export function ChatPanel({ product, visible, onClose, onResetProduct }: Props) {
  const { messages, loading, historyFailed, retryHistory, ...composer } =
    useSupportChat(product?.id ?? null, visible);

  return (
    <div className={styles.chat}>
      <header className={styles.header}>
        <div>
          <h2>Чат поддержки</h2>
          {product && (
            <div className={styles.context}>
              <span>Мотоцикл: {product.name}</span>
              <button type="button" onClick={onResetProduct}>Сбросить выбор</button>
            </div>
          )}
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
