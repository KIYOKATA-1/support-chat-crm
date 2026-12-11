"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { createClient, deleteClient, listClients, updateClient, type Client } from "../clients-api";
import styles from "./client-list.module.scss";

export function ClientList() {
  const [clients, setClients] = useState<Client[] | null>(null);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [editing, setEditing] = useState<Client | null>(null);
  const [busy, setBusy] = useState(false);
  const pending = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    listClients(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setClients(result);
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setLoadError("Не удалось загрузить список клиентов. Обновите страницу.");
        }
      });
    return () => controller.abort();
  }, []);

  async function runAction(action: () => Promise<void>) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setActionError("");
    try {
      await action();
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Не удалось выполнить действие.");
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    void runAction(async () => {
      const client = await createClient(
        String(fields.get("username")).trim(),
        String(fields.get("password")),
      );
      setClients((current) => [...(current ?? []), client]);
      form.reset();
    });
  }

  function save(event: FormEvent<HTMLFormElement>, id: number) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    void runAction(async () => {
      const client = await updateClient(id, String(fields.get("username")).trim());
      setClients((current) => current?.map((item) => item.id === id ? client : item) ?? null);
      setEditing(null);
    });
  }

  function remove(client: Client) {
    if (pending.current || !window.confirm(`Удалить аккаунт клиента «${client.username}»?`)) return;
    void runAction(async () => {
      await deleteClient(client.id);
      setClients((current) => current?.filter((item) => item.id !== client.id) ?? null);
      if (editing?.id === client.id) setEditing(null);
    });
  }

  return (
    <section className={styles.management} aria-label="Управление клиентами" aria-busy={busy}>
      {loadError && <p role="alert">{loadError}</p>}
      {!clients && !loadError && <p role="status">Загружаем список клиентов…</p>}
      {clients && (
        <div className={styles.workspace}>
          <div className={styles.forms}>
            <form method="post" onSubmit={add} className={styles.form}>
              <h2>Добавить клиента</h2>
              <fieldset disabled={busy}>
                <label>
                  Логин
                  <input name="username" required maxLength={128} />
                </label>
                <label>
                  Пароль
                  <input name="password" type="password" autoComplete="new-password" required minLength={15} maxLength={1024} aria-describedby="client-password-hint" />
                </label>
                <small id="client-password-hint">От 15 до 1024 символов.</small>
                <button type="submit">Добавить клиента</button>
              </fieldset>
            </form>

            {editing && (
              <form key={editing.id} method="post" onSubmit={(event) => save(event, editing.id)} className={styles.form}>
                <h2>Редактировать клиента</h2>
                <fieldset disabled={busy}>
                  <label>
                    Новый логин
                    <input name="username" defaultValue={editing.username} required maxLength={128} />
                  </label>
                  <div className={styles.actions}>
                    <button type="submit">Сохранить</button>
                    <button type="button" onClick={() => { setEditing(null); setActionError(""); }}>Отмена</button>
                  </div>
                </fieldset>
              </form>
            )}

            {actionError && <p className={styles.error} role="alert">{actionError}</p>}
          </div>
          <section className={styles.directory} aria-labelledby="client-list-heading">
            <h2 id="client-list-heading">Список клиентов</h2>
            {clients.length === 0 ? <p>Клиентов пока нет.</p> : (
              <ul className={styles.list}>
                {clients.map((client) => (
                  <li key={client.id}>
                    <strong>{client.username}</strong>
                    <span>ID {client.id}</span>
                    <div className={styles.actions}>
                      <button type="button" disabled={busy} onClick={() => { setEditing(client); setActionError(""); }}>Редактировать</button>
                      <button className={styles.danger} type="button" disabled={busy} onClick={() => remove(client)}>Удалить</button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}
    </section>
  );
}
