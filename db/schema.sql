-- The comments below are read back from the database and shown to the model.
CREATE TABLE customers (
    customer_id  integer PRIMARY KEY,
    name         text NOT NULL,
    segment      text NOT NULL CHECK (segment IN ('Consumer', 'Small Business', 'Enterprise')),
    country      text NOT NULL,
    region       text NOT NULL CHECK (region IN ('North America', 'Europe', 'Asia Pacific')),
    signup_date  date NOT NULL
);
COMMENT ON COLUMN customers.segment IS 'Consumer, Small Business or Enterprise';
COMMENT ON COLUMN customers.country IS 'Full English name, e.g. United States';
COMMENT ON COLUMN customers.region IS 'North America, Europe or Asia Pacific';

CREATE TABLE products (
    product_id  integer PRIMARY KEY,
    name        text NOT NULL UNIQUE,
    category    text NOT NULL,
    list_price  numeric(10,2) NOT NULL,
    unit_cost   numeric(10,2) NOT NULL
);
COMMENT ON COLUMN products.category IS 'Laptops, Phones, Audio, Accessories or Furniture';
COMMENT ON COLUMN products.unit_cost IS 'What one unit costs us';

CREATE TABLE orders (
    order_id     integer PRIMARY KEY,
    customer_id  integer NOT NULL REFERENCES customers,
    order_date   date NOT NULL,
    channel      text NOT NULL CHECK (channel IN ('Web', 'Mobile', 'Store')),
    status       text NOT NULL CHECK (status IN ('completed', 'shipped', 'cancelled'))
);
COMMENT ON COLUMN orders.channel IS 'Web, Mobile or Store';
COMMENT ON COLUMN orders.status IS 'completed, shipped or cancelled';

CREATE TABLE order_items (
    order_item_id  integer PRIMARY KEY,
    order_id       integer NOT NULL REFERENCES orders,
    product_id     integer NOT NULL REFERENCES products,
    quantity       integer NOT NULL CHECK (quantity > 0),
    unit_price     numeric(10,2) NOT NULL,
    discount       numeric(3,2) NOT NULL CHECK (discount >= 0 AND discount < 1)
);
COMMENT ON COLUMN order_items.unit_price IS 'Price per unit before discount';
COMMENT ON COLUMN order_items.discount IS 'Fraction off, e.g. 0.10 means 10%';

CREATE TABLE returns (
    return_id      integer PRIMARY KEY,
    order_item_id  integer NOT NULL UNIQUE REFERENCES order_items,
    return_date    date NOT NULL,
    reason         text NOT NULL
);
COMMENT ON TABLE returns IS 'One row per returned order item; the whole line is returned';
COMMENT ON COLUMN returns.reason IS 'Defective, Wrong item, Not as described or Changed mind';

CREATE INDEX ON orders (order_date);
CREATE INDEX ON orders (customer_id);
CREATE INDEX ON order_items (order_id);
CREATE INDEX ON order_items (product_id);
