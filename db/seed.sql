-- Пробные данные для учебного проекта «Буше».
-- Товары, минимальные показанные цены и URL изображений взяты из каталога bushe.ru
-- (разделы «пирожные и эклеры», «кофе», «салаты»; проверено 2026-12-26).
-- Для кофе с ценой «от» указана минимальная цена без выбора объёма/добавок.
-- Кафе, часы работы и остатки ниже вымышлены для проверки API.
-- ON CONFLICT DO NOTHING не сбрасывает изменения после повторного запуска файла.
BEGIN;

INSERT INTO categories (id, name) VALUES
    ('cat-seed-eclairs', 'Эклеры'),
    ('cat-seed-coffee', 'Кофе'),
    ('cat-seed-salads', 'Салаты')
ON CONFLICT (id) DO NOTHING;

INSERT INTO products (id, category_id, name, price, image_url) VALUES
    ('seed-eclair-01', 'cat-seed-eclairs', 'Эклер Ореховое пралине', 32000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2Fo3UTiS9QFS82dkAE7uvv1d3m3wC_9kPUI93h4fGycUY%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy8xOWU1ZGZiNmIxYjY1ZWRiYTkyMzU5MDU4NmQ4ZmYxNC5qcGc.jpg%3Fv%3D3099&w=3840'),
    ('seed-eclair-02', 'cat-seed-eclairs', 'Эклер Малиновый', 26000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FD_m9cxHSGXWpRcabP-urvOp7HlWIgotcmqJtSZXq45U%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9iYjZhYzA2MDFhZjI4N2I5NTY1YjNmNDY1NWJhYjczMi5qcGc.jpg%3Fv%3D3081&w=3840'),
    ('seed-eclair-03', 'cat-seed-eclairs', 'Эклер Кокосовый', 33000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FIDORUiaFvZ3pmSZbBbgfdTfik7JrNWhvXKTt1OfnKLc%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9kYjBlY2NlODAxNTJmZmU0OTBmMzBhZmYxM2U2YmI2ZS5qcGc.jpg%3Fv%3D3126&w=3840'),
    ('seed-eclair-04', 'cat-seed-eclairs', 'Эклер Ягодный', 46000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FAbXgNYjvO1ZMPZuduhtlerkaaeXWTq99tk1JoRwGhf4%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9mOGQwZGZjMTk5ZmYxYTI4YTE3MDk0ZTYxYzY0ODVmNC5qcGc.jpg%3Fv%3D1814&w=3840'),
    ('seed-eclair-05', 'cat-seed-eclairs', 'Эклер Шоколадный', 26000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2F_pYZ1zqeieaWdn9Xrd0qPLRVQ3Eywe_sxr2Oh8TObY0%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9jYmFlZGIwYTUxOGIzZjgyMDhkMzA1ODY2NzQwNzU2ZC5qcGc.jpg%3Fv%3D1003&w=3840'),
    ('seed-eclair-06', 'cat-seed-eclairs', 'Эклер Ванильный', 26000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FgZf79HZ0KrgSyjBEGRXjBfXbmeRYxbu8U5NktwRB1Ak%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy80MGEzNGFjMWFkZjY4MWQ1ZmM4NDEzMjdiZDFhYWFkMy5qcGc.jpg%3Fv%3D977&w=3840'),
    ('seed-coffee-01', 'cat-seed-coffee', 'Эспрессо', 20000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FL0AbLaFlNoD6_M5E8w4h0K1ZIYzYjMdbmOEnLTF8EK8%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9hNjQ2YjIwZjY5YjUxM2U0MjkzMjRiZjg1NmNiODBmNi5qcGc.jpg%3Fv%3D1527&w=3840'),
    ('seed-coffee-02', 'cat-seed-coffee', 'Американо', 23000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FdvbhPyNf1nn2YlrgLBa_39MgHY8cscnfQy-6JXsxs38%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy82YWFiNmRmMDhhZDIwNDQyN2Y1ZjQ5Njc2MDgxNjkxOC5qcGc.jpg%3Fv%3D2465&w=3840'),
    ('seed-coffee-03', 'cat-seed-coffee', 'Фильтр-кофе', 20000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2F-yENTZ2Mf_EQNRnXRGG7WulxYIEBfDrDKUls0BUswag%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9lYWI5NDNiYzkwZDc1Mzk2NDI1YjQwYzhmNDUwM2Q2Ny5qcGc.jpg%3Fv%3D2417&w=3840'),
    ('seed-coffee-04', 'cat-seed-coffee', 'Кофе чёрный (декаф)', 23000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FmoPKS7d3L4SSgU2OjeVnc9BDp32n-OfB4LWsiIphD1M%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy8wNzAzZjVhZmVmZjk2MTA1NTVmZGE0ODdhYWVmNWE0NC5qcGc.jpg%3Fv%3D2822&w=3840'),
    ('seed-coffee-05', 'cat-seed-coffee', 'Капучино', 25000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FaKNzwNc4sJ4rp_ZXzJjqezIv32obzu0dNZxW-vmQ9R4%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9hM2M0MWNmZjdjMGQ5MGU2NzFhNzU1ZDEzMTU4YWNlNy5qcGc.jpg%3Fv%3D1695&w=3840'),
    ('seed-coffee-06', 'cat-seed-coffee', 'Латте', 27000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FV6Z_DxbH95qFKKU-1b2ohC7k-cwE8vPp9cCmF5RzGHs%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy8yMWIzYTk5NTQxZGMzYjc0YTZkYzJjOTVjMjA2Yzc5Ny5qcGc.jpg%3Fv%3D1696&w=3840'),
    ('seed-coffee-07', 'cat-seed-coffee', 'Флэт', 29000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2Fd-sloChfOrTJZ-k3ofKdQjj7MZtqz2f0owd2IpMMrlM%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy8xN2MwN2I4MDY3MGQ3ZTZlZDI2YTgwMGJjMTBlY2I4ZS5qcGc.jpg%3Fv%3D2414&w=3840'),
    ('seed-coffee-08', 'cat-seed-coffee', 'Раф с апельсином', 38000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FWeI-x92td4R9TcT49d93HvpqeI_Xaka55szorgDGiwM%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy85ZTIzZDZiMDEyNTNlMWI0ZDQyNDlhMTI2ZDY2ZjdkYy5qcGc.jpg%3Fv%3D2968&w=3840'),
    ('seed-coffee-09', 'cat-seed-coffee', 'Раф яблоко-корица', 38000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FdAUmQIMVKDW2RPXE_IRKEiU38-VJdmBF9i0YixWhS5U%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9lZmE2MTVmMjJkOTY0ZTUyNGVmNjc4YjBkNjI2OGU4ZC5qcGc.jpg%3Fv%3D2969&w=3840'),
    ('seed-coffee-10', 'cat-seed-coffee', 'Латте солёная карамель', 39000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2F9NcDnULMzd44r4H8kTz5ZRtZbIJ01s6qxqm6dA-K5YY%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy83M2MyNzBhZmQ3ZGRkYjcyNmY5ZGI2MDQzOGUwYjVjYy5qcGc.jpg%3Fv%3D1917&w=3840'),
    ('seed-salad-01', 'cat-seed-salads', 'Салат с тунцом, овощами и пармезаном', 52000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FMYP0uEyDUAo72LolOkqP8CCMecgj1W-NbOdeZ6W-hbk%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy8xOTMzOTMzNTU3MGVjMDY0NDIxODkyNzVlNjBjNTdmYy5qcGc.jpg%3Fv%3D2243&w=3840'),
    ('seed-salad-02', 'cat-seed-salads', 'Салат с курицей, овощами и пармезаном', 52000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FrHAWnv9kOekDQJr3yVQDrb59pw4rlu4j8fcoIz3bMiA%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy81MmIzN2M3YjE5YzNmODQ2MWVhMTk0NmNmMmQ1ZGY1OC5qcGc.jpg%3Fv%3D1303&w=3840'),
    ('seed-salad-03', 'cat-seed-salads', 'Салат зелёный с лососем и яйцом пашот', 68000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FYnkl2AlWyGRm_0y_uY4Y-ws93DVuG1V_GTecoKpBRHI%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy9iMjRlYmZjYzMyNTE1NDdhYTE0YTQ3ZDExMWM2YTI4Yi5qcGc.jpg%3Fv%3D1307&w=3840'),
    ('seed-salad-04', 'cat-seed-salads', 'Салат зелёный с авокадо и яйцом пашот', 58000, 'https://bushe.ru/_next/image?q=75&url=https%3A%2F%2Fimgproxy.bushe.ru%2FfPb5JWdH_tMVE72o3ENpGzUmY3zx5TFNYETg77m2l5g%2Fq%3A95%2Fw%3A440%2Fh%3A336%2Frt%3Afill%2Fel%3A1%2FaHR0cHM6Ly9idXNoZS5ydS9maWxlcy8yZmZjZWQ0NDcxMGY1ZjMzNzIzMDMyOGQwYjRjMmFmYy5qcGc.jpg%3Fv%3D1302&w=3840')
ON CONFLICT (id) DO NOTHING;

INSERT INTO cafes (id, name, address, time_zone) VALUES
    ('seed-cafe-01', 'Учебное кафе №1', 'Санкт-Петербург, ул. Примерная, 7', 'Europe/Moscow'),
    ('seed-cafe-02', 'Учебное кафе №2', 'Санкт-Петербург, ул. Примерная, 8', 'Europe/Moscow')
ON CONFLICT (id) DO NOTHING;

INSERT INTO opening_hours (cafe_id, day_of_week, opens_at, closes_at)
SELECT c.id, d.day_of_week, '09:00'::time, '21:00'::time
FROM (VALUES ('seed-cafe-01'), ('seed-cafe-02')) AS c(id)
CROSS JOIN generate_series(1, 7) AS d(day_of_week)
ON CONFLICT DO NOTHING;

INSERT INTO stock (cafe_id, product_id, quantity)
SELECT c.id, p.id,
       CASE WHEN p.id = 'seed-eclair-06' AND c.id = 'seed-cafe-01' THEN 0
            WHEN p.id = 'seed-salad-04' AND c.id = 'seed-cafe-02' THEN 0
            ELSE 5 END
FROM products AS p
CROSS JOIN (VALUES ('seed-cafe-01'), ('seed-cafe-02')) AS c(id)
WHERE p.category_id IN ('cat-seed-eclairs', 'cat-seed-coffee', 'cat-seed-salads')
ON CONFLICT (cafe_id, product_id) DO NOTHING;

COMMIT;

