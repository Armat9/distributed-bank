-- 1000 customers, one account each, balance 1000.00. Safe to run again.
INSERT INTO customers (id, name, email)
SELECT md5('customer' || i::STRING)::UUID,
       'Customer ' || i::STRING,
       'customer' || i::STRING || '@example.com'
FROM generate_series(1, 1000) AS g(i)
ON CONFLICT (id) DO NOTHING;

INSERT INTO accounts (id, customer_id, balance)
SELECT md5('account' || i::STRING)::UUID,
       md5('customer' || i::STRING)::UUID,
       1000.00
FROM generate_series(1, 1000) AS g(i)
ON CONFLICT (id) DO NOTHING;

-- Split each table into 3 ranges and spread them over the 3 nodes.
ALTER TABLE accounts SPLIT AT VALUES
    ('55555555-5555-5555-5555-555555555555'),
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa');
ALTER TABLE transfers SPLIT AT VALUES
    ('55555555-5555-5555-5555-555555555555'),
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa');
ALTER TABLE accounts SCATTER;
ALTER TABLE transfers SCATTER;
