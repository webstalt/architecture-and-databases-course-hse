-- Однократное обновление ранее созданной базы для интервала самовывоза.
-- Существующие заказы, если они есть, получают часовой интервал от requested_at.
BEGIN;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS requested_until TIMESTAMPTZ;
UPDATE orders SET requested_until = requested_at + INTERVAL '1 hour'
WHERE requested_until IS NULL;
ALTER TABLE orders ALTER COLUMN requested_until SET NOT NULL;
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_orders_pickup_window'
    ) THEN
        ALTER TABLE orders ADD CONSTRAINT ck_orders_pickup_window CHECK (
            requested_until > requested_at
            AND requested_until <= requested_at + INTERVAL '1 hour'
        );
    END IF;
END $$;
COMMIT;
