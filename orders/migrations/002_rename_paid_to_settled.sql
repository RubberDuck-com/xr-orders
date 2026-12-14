-- 'paid' is now 'settled': payment captured and the order final. Existing rows are moved over.
UPDATE orders SET status = 'settled' WHERE status = 'paid';
