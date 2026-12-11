"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  closeTicket, listTickets, readTicket, sendTicketReply, type Ticket, type TicketDetail,
} from "../../tickets-api";
import styles from "./ticket-inbox.module.scss";

const statusLabels = { new: "Новая", in_progress: "В работе", closed: "Закрыта" };
const replyDate = new Intl.DateTimeFormat("ru", { dateStyle: "medium", timeStyle: "short" });
const maxReplyLength = 2000;
const refreshInterval = 2500;

function TicketStatus({ status }: { status: Ticket["status"] }) {
  return <span className={styles.status} data-status={status}>{statusLabels[status]}</span>;
}

function TicketCard({ id, onUpdate }: { id: number; onUpdate: (ticket: Ticket) => void }) {
  const [ticket, setTicket] = useState<TicketDetail | null>(null);
  const [failed, setFailed] = useState(false);
  const [draft, setDraft] = useState("");
  const [action, setAction] = useState<"send" | "close" | null>(null);
  const [error, setError] = useState("");
  const pending = useRef(false);
  const updateVersion = useRef(0);
  const content = draft.trim();
  const tooLong = Array.from(content).length > maxReplyLength;

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    let loaded = false;
    let closed = false;

    async function refresh() {
      const version = updateVersion.current;
      try {
        if (!pending.current) {
          const result = await readTicket(id, controller.signal);
          if (!controller.signal.aborted && version === updateVersion.current) {
            loaded = true;
            closed = result.status === "closed";
            setFailed(false);
            setTicket(result);
          }
        }
      } catch {
        if (!controller.signal.aborted && !loaded) setFailed(true);
      } finally {
        if (!controller.signal.aborted && !closed) timer = setTimeout(refresh, refreshInterval);
      }
    }

    void refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [id]);

  async function update(action: "send" | "close") {
    if (pending.current || !ticket || ticket.status === "closed") return;
    if (action === "send" && (!content || tooLong)) return;
    pending.current = true;
    updateVersion.current += 1;
    setAction(action);
    setError("");
    try {
      const updated = action === "send" ? await sendTicketReply(id, content) : await closeTicket(id);
      setTicket(updated);
      onUpdate(updated);
      if (action === "send") setDraft("");
    } catch (error) {
      setError(error instanceof Error ? error.message : "Не удалось обновить заявку.");
    } finally {
      pending.current = false;
      setAction(null);
    }
  }

  function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void update("send");
  }

  if (failed) return <p className={styles.placeholder} role="alert">Не удалось открыть заявку.</p>;
  if (!ticket) return <p className={styles.placeholder} role="status">Загружаем заявку…</p>;

  return (
    <article className={styles.card} aria-labelledby="ticket-heading">
      <div className={styles.heading}>
        <h2 id="ticket-heading">Заявка №{ticket.id}</h2>
        <TicketStatus status={ticket.status} />
      </div>
      <dl className={styles.product}>
        <dt>Клиент</dt>
        <dd>{ticket.client?.username ?? "Аккаунт недоступен"}</dd>
        <dt>Мотоцикл</dt>
        <dd>{ticket.product ? `${ticket.product.name} (${ticket.product.sku})` : "Не выбран"}</dd>
      </dl>
      <section className={styles.question}>
        <h3>Вопрос клиента</h3>
        <p className={styles.message}>{ticket.request_text}</p>
      </section>
      {ticket.status !== "closed" && (
        <form className={styles.replyForm} onSubmit={send} aria-busy={action !== null}>
          <label htmlFor="manager-reply">Ответ</label>
          <textarea
            id="manager-reply"
            rows={4}
            value={draft}
            readOnly={action !== null}
            aria-invalid={tooLong}
            onChange={(event) => setDraft(event.target.value)}
          />
          {tooLong && <p role="alert">Ответ должен содержать не больше 2000 символов.</p>}
          <button type="submit" disabled={!content || tooLong || action !== null}>
            {action === "send" ? "Отправляем…" : "Отправить ответ"}
          </button>
        </form>
      )}
      {error && <p role="alert">{error}</p>}
      {ticket.messages.length > 0 && (
        <section className={styles.replies} aria-labelledby="manager-replies-heading">
          <h3 id="manager-replies-heading">Переписка по заявке</h3>
          <ol className={styles.transcript} role="list" aria-live="polite">
            {ticket.messages.map((message) => (
              <li key={message.id}>
                <strong>{message.role === "manager" ? "Менеджер" : "Клиент"}</strong>{" "}
                <time dateTime={message.created_at}>{replyDate.format(new Date(message.created_at))}</time>
                <p className={styles.message}>{message.content}</p>
              </li>
            ))}
          </ol>
        </section>
      )}
      {ticket.status !== "closed" && (
        <footer className={styles.ticketActions}>
          <button type="button" disabled={action !== null} onClick={() => void update("close")}>
            {action === "close" ? "Закрываем…" : "Закрыть заявку"}
          </button>
        </footer>
      )}
    </article>
  );
}

export function TicketInbox() {
  const [tickets, setTickets] = useState<Ticket[] | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    listTickets(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setTickets(result);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, []);

  function updateStatus(updated: Ticket) {
    setTickets((current) => current?.map((ticket) =>
      ticket.id === updated.id ? { ...ticket, status: updated.status } : ticket
    ) ?? null);
  }

  return (
    <div className={styles.workspace}>
      <section className={styles.inbox} aria-labelledby="tickets-heading">
        <h2 id="tickets-heading">Список заявок</h2>
        {failed && <p role="alert">Не удалось загрузить заявки.</p>}
        {!failed && !tickets && <p role="status">Загружаем заявки…</p>}
        {tickets?.length === 0 && <p>Заявок пока нет.</p>}
        {!!tickets?.length && (
          <ul className={styles.list}>
            {tickets.map((ticket) => (
              <li key={ticket.id}>
                <button
                  type="button"
                  aria-pressed={ticket.id === selected}
                  onClick={() => setSelected(ticket.id === selected ? null : ticket.id)}
                >
                  <span className={styles.heading}>
                    <strong>№{ticket.id}</strong>
                    <TicketStatus status={ticket.status} />
                  </span>
                  <span className={styles.message}>{ticket.request_text}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
      {selected !== null
        ? <TicketCard key={selected} id={selected} onUpdate={updateStatus} />
        : !!tickets?.length && <p className={styles.placeholder}>Выберите заявку, чтобы открыть карточку.</p>}
    </div>
  );
}
