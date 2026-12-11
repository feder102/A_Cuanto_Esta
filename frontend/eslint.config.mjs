import { FlatCompat } from "@eslint/eslintrc";

const compat = new FlatCompat({ baseDirectory: import.meta.dirname });

const eslintConfig = [
  { ignores: [".next/**", "node_modules/**", "next-env.d.ts"] },
  ...compat.extends("next/core-web-vitals", "next/typescript"),
  {
    // Las imágenes de producto vienen de los CDN de ~9 supermercados distintos: next/image
    // exigiría listar cada dominio en next.config y pasaría miles de fotos por la
    // optimización de Vercel (cuota gratuita limitada). <img> directo es lo adecuado acá.
    rules: { "@next/next/no-img-element": "off" },
  },
];

export default eslintConfig;
