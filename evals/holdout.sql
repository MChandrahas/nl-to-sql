-- 20 questions kept apart from questions.sql. Don't change the prompt because of a
-- failure here: this set shows whether fixes made for the 50 also help elsewhere.

-- Q: How many products do we sell?
SELECT COUNT(*) FROM products;
-- Q: Which customer segments do our Australian customers belong to?
SELECT DISTINCT segment FROM customers WHERE country = 'Australia';
-- Q: List the furniture products and their list prices.
SELECT name, list_price FROM products WHERE category = 'Furniture';
-- Q: What percentage of our customers are in North America?
SELECT 100.0 * COUNT(*) FILTER (WHERE region = 'North America') / COUNT(*) FROM customers;
-- Q: How many orders were placed in the first quarter of 2025?
SELECT COUNT(*) FROM orders WHERE order_date >= '2025-01-01' AND order_date < '2025-04-01';
-- Q: Show the number of orders per month in 2024.
SELECT DATE_TRUNC('month', order_date)::date, COUNT(*) FROM orders WHERE order_date >= '2024-01-01' AND order_date < '2025-01-01' GROUP BY 1;
-- Q: Which weekday had the most orders in 2025? Give the weekday name and the number of orders.
SELECT TRIM(TO_CHAR(order_date, 'Day')), COUNT(*) FROM orders WHERE order_date >= '2025-01-01' AND order_date < '2026-01-01' GROUP BY 1 ORDER BY 2 DESC LIMIT 1;
-- Q: Which customer has placed the most orders? Give the name and the number of orders.
SELECT c.name, COUNT(*) FROM orders o JOIN customers c USING (customer_id) GROUP BY c.customer_id, c.name ORDER BY 2 DESC LIMIT 1;
-- Q: How many customers have had at least one order cancelled?
SELECT COUNT(DISTINCT customer_id) FROM orders WHERE status = 'cancelled';
-- Q: How many orders contain at least two different products?
SELECT COUNT(*) FROM (SELECT order_id FROM order_items GROUP BY 1 HAVING COUNT(DISTINCT product_id) >= 2) t;
-- Q: On average, how many days pass between a customer's signup and their first order?
SELECT AVG(f.first_order - c.signup_date) FROM customers c JOIN (SELECT customer_id, MIN(order_date) AS first_order FROM orders GROUP BY 1) f USING (customer_id);
-- Q: What was revenue from customers in Japan in 2024?
SELECT SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN customers c USING (customer_id) WHERE o.status <> 'cancelled' AND c.country = 'Japan' AND o.order_date >= '2024-01-01' AND o.order_date < '2025-01-01';
-- Q: Which product category brought in the least revenue in 2024? Give the category and its revenue.
SELECT p.category, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' AND o.order_date >= '2024-01-01' AND o.order_date < '2025-01-01' GROUP BY 1 ORDER BY 2 LIMIT 1;
-- Q: Show quarterly profit for 2025.
SELECT DATE_TRUNC('quarter', o.order_date)::date, SUM(oi.quantity * (oi.unit_price * (1 - oi.discount) - p.unit_cost)) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' GROUP BY 1;
-- Q: How many units were sold in each category?
SELECT p.category, SUM(oi.quantity) FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: What is the average order value for each customer segment?
SELECT c.segment, SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) / COUNT(DISTINCT o.order_id) FROM orders o JOIN order_items oi USING (order_id) JOIN customers c USING (customer_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: What percentage of total revenue comes from each sales channel?
SELECT o.channel, 100 * SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) / SUM(SUM(oi.quantity * oi.unit_price * (1 - oi.discount))) OVER () FROM orders o JOIN order_items oi USING (order_id) WHERE o.status <> 'cancelled' GROUP BY 1;
-- Q: What is the return rate for each sales channel, as a percentage?
SELECT o.channel, 100.0 * COUNT(r.return_id) / COUNT(*) FROM orders o JOIN order_items oi USING (order_id) LEFT JOIN returns r USING (order_item_id) WHERE o.status = 'completed' GROUP BY 1;
-- Q: How many items were returned in each month of 2025?
SELECT DATE_TRUNC('month', return_date)::date, COUNT(*) FROM returns WHERE return_date >= '2025-01-01' AND return_date < '2026-01-01' GROUP BY 1;
-- Q: What is the longest time, in days, between an order and the return of one of its items?
SELECT MAX(r.return_date - o.order_date) FROM returns r JOIN order_items oi USING (order_item_id) JOIN orders o USING (order_id);
