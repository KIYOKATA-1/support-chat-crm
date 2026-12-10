"use client";

import { useEffect, useId, useRef, useState } from "react";
import { ChatPanel } from "../chat-panel/chat-panel";
import styles from "./chat-widget.module.scss";

export function ChatWidget({ username }: { username: string }) {
  const [open, setOpen] = useState(false);
  const [started, setStarted] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const panelId = useId();

  function close() {
    setOpen(false);
    trigger.current?.focus();
  }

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
  }, [open]);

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
        {started && (
          <ChatPanel
            storageKey={`support-chat.conversation-id:client:${username}`}
            visible={open}
            onClose={close}
          />
        )}
      </div>
      <button
        type="button"
        ref={trigger}
        className={styles.trigger}
        aria-controls={panelId}
        aria-expanded={open}
        onClick={() => {
          if (open) close();
          else {
            setStarted(true);
            setOpen(true);
          }
        }}
      >
        Чат поддержки
      </button>
    </div>
  );
}
