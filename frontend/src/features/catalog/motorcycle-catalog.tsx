import { useCallback, useEffect, useState } from "react";
import { ChatWidget } from "@/features/support-chat/components/chat-widget/chat-widget";
import styles from "./motorcycle-catalog.module.scss";

type Motorcycle = {
  id: number;
  sku: string;
  name: string;
  category: string;
  model_year: number;
  engine_cc: number;
  price_kzt: number;
  stock_quantity: number;
};

const formatNumber = new Intl.NumberFormat("ru-KZ");

export function MotorcycleCatalog({ username }: { username: string }) {
  const storageKey = `support-chat.product-id:client:${username}`;
  const [products, setProducts] = useState<Motorcycle[] | null>(null);
  const [selected, setSelected] = useState<Motorcycle | null>(null);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function load() {
      try {
        const response = await fetch("/api/products", {
          cache: "no-store",
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("Catalog request failed");
        const catalog: Motorcycle[] = await response.json();
        if (controller.signal.aborted) return;
        setProducts(catalog);
        try {
          const remembered = Number(localStorage.getItem(storageKey));
          const product = catalog.find(({ id }) => id === remembered);
          if (product) {
            setSelected(product);
            setOpen(true);
          }
        } catch {
          error
        }
      } catch {
        if (!controller.signal.aborted) setError(true);
      }
    }

    void load();
    return () => controller.abort();
  }, [attempt, storageKey]);

  function askAbout(product: Motorcycle) {
    setSelected(product);
    setOpen(true);
    try {
      localStorage.setItem(storageKey, String(product.id));
    } catch {
      error
    }
  }

  const setChatOpen = useCallback((value: boolean) => {
    setOpen(value);
    if (value) setSelected(null);
    try {
      localStorage.removeItem(storageKey);
    } catch {
      error
    }
  }, [storageKey]);

  return (
    <>
      <section className={styles.catalog} aria-labelledby="catalog-heading">
        <h2 id="catalog-heading">Каталог мотоциклов</h2>
        {error ? (
          <div>
            <p role="alert">Не удалось загрузить каталог.</p>
            <button type="button" onClick={() => {
              setError(false);
              setAttempt((current) => current + 1);
            }}>
              Повторить
            </button>
          </div>
        ) : products === null ? (
          <p role="status">Загружаем каталог…</p>
        ) : products.length === 0 ? (
          <p>Каталог пока пуст.</p>
        ) : (
          <ul className={styles.grid}>
            {products.map((product) => (
              <li className={styles.card} key={product.id}>
                <p className={styles.details}>{product.category} · {product.model_year} · {product.engine_cc} см³</p>
                <h3>{product.name}</h3>
                <p className={styles.price}>{formatNumber.format(product.price_kzt)} ₸</p>
                <p className={styles.details}>
                  {product.stock_quantity > 0
                    ? `В наличии: ${product.stock_quantity} шт.`
                    : "Сейчас нет в наличии"}
                </p>
                <button type="button" onClick={() => askAbout(product)}>
                  Спросить о мотоцикле
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
      <ChatWidget username={username} product={selected} open={open} onOpenChange={setChatOpen} />
    </>
  );
}
