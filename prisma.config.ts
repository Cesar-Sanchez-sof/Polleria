import dotenv from "dotenv";
import { defineConfig } from "prisma/config";

// Con prisma.config.ts, Prisma ya no carga el .env por su cuenta: se hace aquí.
// `quiet` evita el mensaje informativo de dotenv en cada comando del CLI.
dotenv.config({ quiet: true });

export default defineConfig({
  schema: "prisma/schema.prisma",
  migrations: {
    // Reemplaza al bloque obsoleto `package.json#prisma` (se elimina en Prisma 7).
    seed: "tsx prisma/seed.ts",
  },
});
