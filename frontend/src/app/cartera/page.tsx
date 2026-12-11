import type { Metadata } from "next";
import CarteraContent from "./CarteraContent";

export const metadata: Metadata = {
  title: "Mi cartera",
  description: "Posiciones abiertas y operaciones cerradas de mi cartera real.",
  robots: { index: false, follow: false },
};

export default function CarteraPage() {
  return <CarteraContent />;
}
