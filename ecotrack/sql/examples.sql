-- Example SQL queries for EcoTrack

-- 1) Insert a user
INSERT INTO users (email, name, password_hash)
VALUES ('user@example.com', 'Demo User', '<hashed_password_here>');

-- 2) Insert a food item (name, unit, kg_co2_per_kg)
INSERT INTO food_items (name, unit, kg_co2_per_kg)
VALUES ('rice', 'kg', 2.7);

-- 3) Record a consumption of 150 grams of rice by user 1 on today's date
INSERT INTO carbon_data (user_id, food_item_id, quantity_grams, emission_kg, consumed_at)
SELECT 1, fi.id, 150, (150/1000.0) * fi.kg_co2_per_kg, CURRENT_DATE
FROM food_items fi WHERE fi.name = 'rice';

-- 4) Daily total emissions for a user
SELECT consumed_at AS day, ROUND(SUM(emission_kg), 4) AS total_kg
FROM carbon_data
WHERE user_id = 1
GROUP BY consumed_at
ORDER BY consumed_at DESC
LIMIT 7;

-- 5) Weekly and monthly totals
SELECT ROUND(SUM(emission_kg),4) AS week_total
FROM carbon_data
WHERE user_id = 1 AND consumed_at BETWEEN DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY) AND CURDATE();

SELECT ROUND(SUM(emission_kg),4) AS month_total
FROM carbon_data
WHERE user_id = 1 AND consumed_at BETWEEN DATE_FORMAT(CURDATE(), '%Y-%m-01') AND CURDATE();
