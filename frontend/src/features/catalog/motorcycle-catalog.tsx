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
  description: string;
};

const formatNumber = new Intl.NumberFormat("ru-KZ");

export function MotorcycleCatalog({ username }: { username: string }) {
  const storageKey = `support-chat.product-id:client:${username}`;
  const openKey = `support-chat.open:client:${username}`;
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
            setSelected((current) => current ?? product);
          }
          if (sessionStorage.getItem(openKey) === "true") setOpen(true);
        } catch {
          // The catalog works without local storage.
        }
      } catch {
        if (!controller.signal.aborted) setError(true);
      }
    }

    void load();
    return () => controller.abort();
  }, [attempt, openKey, storageKey]);

  const setChatOpen = useCallback(
    (value: boolean) => {
      setOpen(value);
      try {
        sessionStorage.setItem(openKey, String(value));
      } catch {
        // The widget works without session storage.
      }
    },
    [openKey],
  );

  function askAbout(product: Motorcycle) {
    setSelected(product);
    setChatOpen(true);
    try {
      localStorage.setItem(storageKey, String(product.id));
    } catch {
      // The current selection is already stored in state.
    }
  }

  function resetProduct() {
    setSelected(null);
    try {
      localStorage.removeItem(storageKey);
    } catch {
      // The widget can still reset the selection in memory.
    }
  }

  return (
    <>
      <section className={styles.catalog} aria-labelledby="catalog-heading">
        <h1 id="catalog-heading">Каталог мотоциклов</h1>
        {error ? (
          <div className={styles.state}>
            <p role="alert">Не удалось загрузить каталог.</p>
            <button
              type="button"
              onClick={() => {
                setError(false);
                setAttempt((current) => current + 1);
              }}
            >
              Повторить
            </button>
          </div>
        ) : products === null ? (
          <p className={styles.state} role="status">
            Загружаем каталог…
          </p>
        ) : products.length === 0 ? (
          <p className={styles.state}>Каталог пока пуст.</p>
        ) : (
          <ul className={styles.grid}>
            {products.map((product) => (
              <li className={styles.card} key={product.id}>
                <p className={styles.category}>{product.category}</p>
                <h2>{product.name}</h2>
                <p className={styles.details}>
                  {product.model_year} · {product.engine_cc} см³
                </p>
                {product.description && (
                  <p className={styles.description}>{product.description}</p>
                )}
                <div className={styles.offer}>
                  <p className={styles.price}>
                    {formatNumber.format(product.price_kzt)} ₸
                  </p>
                  <p
                    className={styles.stock}
                    data-available={product.stock_quantity > 0}
                  >
                    {product.stock_quantity > 0
                      ? `В наличии: ${product.stock_quantity} шт.`
                      : "Сейчас нет в наличии"}
                  </p>
                  <button type="button" onClick={() => askAbout(product)}>
                    Узнать подробнее
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
      <ChatWidget
        product={selected}
        open={open}
        onOpenChange={setChatOpen}
        onResetProduct={resetProduct}
      />
    </>
  );
}
