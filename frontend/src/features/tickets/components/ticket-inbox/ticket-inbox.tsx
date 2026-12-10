"use client";

import { useEffect, useState } from "react";
import { listTickets, readTicket, type Ticket, type TicketDetail } from "../../tickets-api";
import styles from "./ticket-inbox.module.scss";

const sourceLabels = { web: "Веб-чат", whatsapp: "WhatsApp" };
const statusLabels = { new: "Новая", in_progress: "В работе", closed: "Закрыта" };

function TicketCard({ id }: { id: number }) {
  const [ticket, setTicket] = useState<TicketDetail | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    readTicket(id, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setTicket(result);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, [id]);

  if (failed) return <p role="alert">Не удалось открыть заявку.</p>;
  if (!ticket) return <p role="status">Загружаем заявку…</p>;

  return (
    <article className={styles.card} aria-labelledby="ticket-heading">
      <h3 id="ticket-heading">Заявка №{ticket.id}</h3>
      <p><strong>{sourceLabels[ticket.source]}</strong> · {statusLabels[ticket.status]}</p>
      <p className={styles.message}>{ticket.request_text}</p>
      <h4>История диалога</h4>
      <ol>
        {ticket.messages.map((message) => (
          <li key={message.id}>
            <strong>{message.role === "user" ? "Клиент" : "Бот поддержки"}</strong>
            <p className={styles.message}>{message.content}</p>
          </li>
        ))}
      </ol>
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

  return (
    <section className={styles.inbox} aria-labelledby="tickets-heading">
      <h2 id="tickets-heading">Заявки</h2>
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
                <strong>№{ticket.id} · {sourceLabels[ticket.source]}</strong>
                <span>{statusLabels[ticket.status]}</span>
                <span className={styles.message}>{ticket.request_text}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {selected !== null && <TicketCard key={selected} id={selected} />}
    </section>
  );
}
