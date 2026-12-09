import type { Metadata } from "next";
import "./globals.scss";

export const metadata: Metadata = {
  title: "Miracle",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
