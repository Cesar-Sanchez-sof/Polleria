-- Clave de la foto del comprobante de pago con Yape (almacenamiento privado). Columna opcional:
-- las ventas anteriores y las que no se pagan con Yape quedan en NULL.
ALTER TABLE "sales_invoice" ADD COLUMN IF NOT EXISTS "yape_proof_key" VARCHAR(300);
