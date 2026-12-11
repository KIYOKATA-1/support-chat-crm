"use client";

import { useCallback, useEffect, useId, useRef } from "react";
import { ChatPanel } from "../chat-panel/chat-panel";
import styles from "./chat-widget.module.scss";

type Props = {
  product: { id: number; name: string } | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onResetProduct: () => void;
};

export function ChatWidget({ product, open, onOpenChange, onResetProduct }: Props) {
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const panelId = useId();

  const close = useCallback(() => {
    onOpenChange(false);
    trigger.current?.focus();
  }, [onOpenChange]);

  useEffect(() => {
    if (!open) return;

    panel.current?.focus();
    function handleEscape(event: KeyboardEvent) {
      if (event.key === "Escape" && !event.defaultPrevented) {
        event.preventDefault();
        close();
      }
    }

    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [close, open, product?.id]);

  return (
    <div className={styles.widget}>
      <div
        id={panelId}
        className={styles.panel}
        ref={panel}
        tabIndex={-1}
        hidden={!open}
        role="region"
        aria-label="Чат поддержки"
      >
        <ChatPanel product={product} visible={open} onClose={close} onResetProduct={onResetProduct} />
      </div>
      <button
        type="button"
        ref={trigger}
        className={styles.trigger}
        aria-controls={panelId}
        aria-expanded={open}
        onClick={() => {
          if (open) close();
          else onOpenChange(true);
        }}
      >
        Чат поддержки
      </button>
    </div>
  );
}
