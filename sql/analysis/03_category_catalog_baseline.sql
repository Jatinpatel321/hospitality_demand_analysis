SET search_path TO hospitality_analytics, public;

SELECT c.category_id,
       c.category_name,
       count(p.product_id) AS product_count,
       round(min(p.unit_price), 2) AS minimum_list_price,
       round(avg(p.unit_price), 2) AS average_list_price,
       round(max(p.unit_price), 2) AS maximum_list_price
FROM categories AS c
LEFT JOIN products AS p ON p.category_id = c.category_id
GROUP BY c.category_id, c.category_name
ORDER BY c.category_id;
