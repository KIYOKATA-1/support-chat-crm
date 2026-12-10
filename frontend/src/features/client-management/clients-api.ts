const clientsUrl = "/api/manager/users";

export type Client = { id: number; username: string; role_id: 1 };

async function checkResponse(response: Response) {
  if (response.ok) return;

  switch (response.status) {
    case 401:
      throw new Error("Сессия истекла. Войдите снова.");
    case 403:
      throw new Error("У вас нет доступа к управлению клиентами.");
    case 404:
      throw new Error("Клиент не найден. Обновите страницу.");
    case 409:
      throw new Error("Этот логин уже занят.");
    case 422:
      throw new Error("Проверьте логин (от 1 до 128 символов) и длину пароля при создании (от 15 до 1024 символов).");
    default:
      throw new Error("Сервис временно недоступен. Попробуйте ещё раз.");
  }
}

export async function listClients(signal: AbortSignal): Promise<Client[]> {
  const response = await fetch(clientsUrl, { cache: "no-store", signal });
  await checkResponse(response);
  return response.json();
}

async function mutateClient(
  path: string,
  method: "POST" | "PATCH" | "DELETE",
  body?: { username: string; password?: string },
) {
  const headers = new Headers({ "X-Manager-Request": "1" });
  if (body) headers.set("Content-Type", "application/json");
  const response = await fetch(`${clientsUrl}${path}`, {
    method,
    headers,
    body: body && JSON.stringify(body),
  }).catch(() => {
    throw new Error("Не удалось связаться с сервером. Попробуйте ещё раз.");
  });
  await checkResponse(response);
  return response;
}

export async function createClient(username: string, password: string): Promise<Client> {
  const response = await mutateClient("", "POST", { username, password });
  return response.json();
}

export async function updateClient(id: number, username: string): Promise<Client> {
  const response = await mutateClient(`/${id}`, "PATCH", { username });
  return response.json();
}

export async function deleteClient(id: number): Promise<void> {
  await mutateClient(`/${id}`, "DELETE");
}
