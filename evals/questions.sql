-- 50 questions, each followed by a hand-written query that gives the known answer.
-- None of them repeats an example from the prompt in app/agent.py.

-- Q: How many customers do we have?
SELECT COUNT(*) FROM customers;
-- Q: How many products are in each category?
SELECT category, COUNT(*) FROM products GROUP BY 1;
-- Q: What is the most expensive product by list price? Give its name and price.
SELECT name, list_price FROM products ORDER BY list_price DESC LIMIT 1;
-- Q: What is the average list price of audio products?
SELECT AVG(list_price) FROM products WHERE category = 'Audio';
-- Q: How many customers are there in each region?
SELECT region, COUNT(*) FROM customers GROUP BY 1;
-- Q: Which countries do our European customers come from?
SELECT DISTINCT country FROM customers WHERE region = 'Europe';
-- Q: How many Enterprise customers are in Canada?
SELECT COUNT(*) FROM customers WHERE segment = 'Enterprise' AND country = 'Canada';
-- Q: How many customers signed up in 2024?
SELECT COUNT(*) FROM customers WHERE signup_date >= '2024-01-01' AND signup_date < '2025-01-01';
-- Q: Which products have a list price under 50 dollars?
SELECT name FROM products WHERE list_price < 50;
-- Q: Which product has the highest margin as a percentage of its list price? Give the name and the percentage.
SELECT name, 100 * (list_price - unit_cost) / list_price FROM products ORDER BY 2 DESC LIMIT 1;
-- Q: How many orders were placed in 2025?
SELECT COUNT(*) FROM orders o WHERE o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01';
-- Q: How many orders are there for each status?
SELECT status, COUNT(*) FROM orders GROUP BY 1;
-- Q: How many orders were cancelled in December 2024?
SELECT COUNT(*) FROM orders WHERE status = 'cancelled' AND order_date BETWEEN '2024-12-01' AND '2024-12-31';
-- Q: What percentage of all orders came through the mobile channel?
SELECT 100.0 * COUNT(*) FILTER (WHERE channel = 'Mobile') / COUNT(*) FROM orders;
-- Q: Which month of 2024 had the most orders? Give the month and the number of orders.
SELECT DATE_TRUNC('month', order_date)::date, COUNT(*) FROM orders o WHERE o.order_date >= '2024-01-01' AND o.order_date < '2025-01-01' GROUP BY 1 ORDER BY 2 DESC LIMIT 1;
-- Q: How many orders were placed on each day of the week? Give the weekday name and the count.
SELECT TRIM(TO_CHAR(order_date, 'Day')), COUNT(*) FROM orders GROUP BY 1;
-- Q: How many orders were placed on a Saturday or Sunday?
SELECT COUNT(*) FROM orders WHERE EXTRACT(isodow FROM order_date) >= 6;
-- Q: What was total revenue?
SELECT SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled';
-- Q: What was total revenue in 2024?
SELECT SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled' AND o.order_date >= '2024-01-01' AND o.order_date < '2025-01-01';
-- Q: What was monthly revenue in 2025?
SELECT DATE_TRUNC('month', o.order_date)::date, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' GROUP BY 1;
-- Q: Show revenue by region.
SELECT c.region, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN customers c USING (customer_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: Show revenue by product category in 2025.
SELECT p.category, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' GROUP BY 1;
-- Q: Show revenue by customer segment.
SELECT c.segment, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN customers c USING (customer_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: Which 5 products brought in the most revenue?
SELECT p.name, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
-- Q: Which 3 countries brought in the least revenue?
SELECT c.country, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN customers c USING (customer_id) WHERE o.status <> 'cancelled' GROUP BY 1 ORDER BY 2 LIMIT 3;
-- Q: Who are the top 10 customers by revenue? Give their names and revenue.
SELECT c.name, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN customers c USING (customer_id) WHERE o.status <> 'cancelled' GROUP BY c.customer_id, c.name ORDER BY 2 DESC LIMIT 10;
-- Q: What was total profit in 2025?
SELECT SUM(oi.quantity * (oi.unit_price * (1 - oi.discount) - p.unit_cost)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01';
-- Q: Show profit by category.
SELECT p.category, SUM(oi.quantity * (oi.unit_price * (1 - oi.discount) - p.unit_cost)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: What is the profit margin, as a percentage of revenue, for each category?
SELECT p.category, 100 * SUM(oi.quantity * (oi.unit_price * (1 - oi.discount) - p.unit_cost)) / SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: What is the average order value?
SELECT SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) / COUNT(DISTINCT o.order_id) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled';
-- Q: What is the average order value for each channel?
SELECT o.channel, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) / COUNT(DISTINCT o.order_id) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: How many units of the Nova X were sold?
SELECT SUM(oi.quantity) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' AND p.name = 'Nova X';
-- Q: Which product sold the most units? Give its name and units sold.
SELECT p.name, SUM(oi.quantity) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' GROUP BY 1 ORDER BY 2 DESC LIMIT 1;
-- Q: What was the best-selling product by revenue in each category? Give the category, product and revenue.
SELECT DISTINCT ON (p.category) p.category, p.name, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' GROUP BY 1, 2 ORDER BY 1, 3 DESC;
-- Q: By what percentage did revenue change from 2024 to 2025?
SELECT 100 * (SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FILTER (WHERE o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01') / SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FILTER (WHERE o.order_date >= '2024-01-01' AND o.order_date < '2025-01-01') - 1) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled';
-- Q: Show quarterly revenue across all years.
SELECT DATE_TRUNC('quarter', o.order_date)::date, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: Show cumulative revenue by month for 2024.
SELECT DATE_TRUNC('month', o.order_date)::date, SUM(SUM(oi.quantity * oi.unit_price * (1 - oi.discount))) OVER (ORDER BY DATE_TRUNC('month', o.order_date)::date) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled' AND o.order_date >= '2024-01-01' AND o.order_date < '2025-01-01' GROUP BY 1;
-- Q: What percentage of total revenue does each region bring in?
SELECT c.region, 100 * SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) / SUM(SUM(oi.quantity * oi.unit_price * (1 - oi.discount))) OVER () FROM orders o JOIN order_items oi USING (order_id) JOIN customers c USING (customer_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: How much revenue did we give up to discounts?
SELECT SUM(oi.quantity * oi.unit_price * oi.discount) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled';
-- Q: How many customers have never placed an order?
SELECT COUNT(*) FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id);
-- Q: How many customers placed more than 20 orders?
SELECT COUNT(*) FROM (SELECT customer_id FROM orders GROUP BY 1 HAVING COUNT(*) > 20) t;
-- Q: What is the average number of different products per order?
SELECT AVG(n) FROM (SELECT COUNT(DISTINCT product_id) AS n FROM order_items GROUP BY order_id) t;
-- Q: How many orders contain both a laptop and an accessory?
SELECT COUNT(*) FROM (SELECT oi.order_id FROM order_items oi JOIN products p USING (product_id) GROUP BY 1 HAVING BOOL_OR(p.category = 'Laptops') AND BOOL_OR(p.category = 'Accessories')) t;
-- Q: How many order items were returned for each reason?
SELECT reason, COUNT(*) FROM returns GROUP BY 1;
-- Q: What is the overall return rate as a percentage?
SELECT 100.0 * COUNT(r.return_id) / COUNT(*) FROM orders o JOIN order_items oi USING (order_id) LEFT JOIN returns r USING (order_item_id) WHERE o.status = 'completed';
-- Q: What is the return rate for each category, as a percentage?
SELECT p.category, 100.0 * COUNT(r.return_id) / COUNT(*) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) LEFT JOIN returns r USING (order_item_id) WHERE o.status = 'completed' GROUP BY 1;
-- Q: Which product was returned as defective most often? Give its name and the number of times.
SELECT p.name, COUNT(*) FROM returns r JOIN order_items oi USING (order_item_id) JOIN products p USING (product_id) WHERE r.reason = 'Defective' GROUP BY 1 ORDER BY 2 DESC LIMIT 1;
-- Q: On average, how many days after the order date were items returned?
SELECT AVG(r.return_date - o.order_date) FROM returns r JOIN order_items oi USING (order_item_id) JOIN orders o USING (order_id);
-- Q: How many customers ordered in 2025 but not in 2024?
SELECT COUNT(DISTINCT o.customer_id) FROM orders o WHERE o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' AND NOT EXISTS (SELECT 1 FROM orders e WHERE e.customer_id = o.customer_id AND e.order_date >= '2024-01-01' AND e.order_date < '2025-01-01');
-- Q: What is the largest single order by revenue? Give the order id and its revenue.
SELECT o.order_id, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled' GROUP BY 1 ORDER BY 2 DESC LIMIT 1;
