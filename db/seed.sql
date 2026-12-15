-- =============================================================================
-- Sample data (fictional people, illustrative costs in INR)
--
-- All dates are RELATIVE to "today in IST", so the dashboard always shows
-- upcoming renewals and expiring warranties no matter when this is loaded.
-- Run after schema.sql:   psql "$DATABASE_URL" -f db/seed.sql
-- =============================================================================

BEGIN;

-- Session-scoped helper: today's date in Indian Standard Time.
CREATE OR REPLACE FUNCTION pg_temp.ist_today() RETURNS DATE AS $$
    SELECT (NOW() AT TIME ZONE 'Asia/Kolkata')::DATE;
$$ LANGUAGE SQL STABLE;

TRUNCATE subscription_renewals, asset_assignments, subscriptions, assets, employees, app_settings
    RESTART IDENTITY CASCADE;

-- -----------------------------------------------------------------------------
-- Employees (8: 7 active, 1 inactive)
-- -----------------------------------------------------------------------------
INSERT INTO employees (employee_id, employee_name, email, department, employment_status) VALUES
    ('EMP-1001', 'Aarav Mehta',     'aarav.mehta@example.com',     'Engineering', 'Active'),
    ('EMP-1002', 'Diya Sharma',     'diya.sharma@example.com',     'Engineering', 'Active'),
    ('EMP-1003', 'Kabir Nair',      'kabir.nair@example.com',      'Finance',     'Active'),
    ('EMP-1004', 'Ananya Iyer',     'ananya.iyer@example.com',     'Operations',  'Active'),
    ('EMP-1005', 'Rohan Gupta',     'rohan.gupta@example.com',     'Sales',       'Active'),
    ('EMP-1006', 'Meera Pillai',    'meera.pillai@example.com',    'Product',     'Active'),
    ('EMP-1007', 'Vikram Singh',    'vikram.singh@example.com',    'Sales',       'Inactive'),
    ('EMP-1008', 'Ishita Banerjee', 'ishita.banerjee@example.com', 'HR',          'Active');

-- -----------------------------------------------------------------------------
-- IT assets (14) - every category and every status represented.
-- Warranty: AST-0003, AST-0006, AST-0011 expire within 30 days (non-retired);
-- AST-0012 is retired with an expiring warranty (must NOT appear on dashboard).
-- AST-0010 is still held by an inactive employee (shows up in recommendations).
-- -----------------------------------------------------------------------------
INSERT INTO assets (asset_code, asset_name, asset_category, brand, model, serial_number,
                    purchase_date, purchase_price, warranty_expiry_date, asset_status,
                    assigned_employee_id, notes) VALUES
    ('AST-0001', 'MacBook Pro 14" M3',      'Laptop',               'Apple',    'MacBook Pro 14 (M3 Pro)', 'C02FX1ABMD6T',
        pg_temp.ist_today() - 420, 219900.00, pg_temp.ist_today() + 675, 'Assigned', 1, 'Primary dev machine'),
    ('AST-0002', 'ThinkPad X1 Carbon',      'Laptop',               'Lenovo',   'X1 Carbon Gen 11',        'PF4XK2M9',
        pg_temp.ist_today() - 300, 154500.00, pg_temp.ist_today() + 795, 'Assigned', 2, NULL),
    ('AST-0003', 'Dell Latitude 7440',      'Laptop',               'Dell',     'Latitude 7440',           'DL7440-88KQ2',
        pg_temp.ist_today() - 1080, 98500.00, pg_temp.ist_today() + 12,  'Assigned', 3, 'Warranty ends soon - consider extended cover'),
    ('AST-0004', 'HP EliteBook 840',        'Laptop',               'HP',       'EliteBook 840 G10',       '5CG3341XYZ',
        pg_temp.ist_today() - 90,  112000.00, pg_temp.ist_today() + 1005, 'Available', NULL, 'Spare laptop for new joiners'),
    ('AST-0005', 'Dell OptiPlex Tower',     'Desktop',              'Dell',     'OptiPlex 7010',           'OPX7010-5521',
        pg_temp.ist_today() - 700, 72000.00,  pg_temp.ist_today() + 395, 'Under Maintenance', NULL, 'PSU replacement in progress'),
    ('AST-0006', 'iPhone 15',               'Mobile Phone',         'Apple',    'iPhone 15 128GB',         'F2LXQ8P1N72',
        pg_temp.ist_today() - 350, 79900.00,  pg_temp.ist_today() + 18,  'Assigned', 5, 'Sales field phone'),
    ('AST-0007', 'Samsung Galaxy S24',      'Mobile Phone',         'Samsung',  'Galaxy S24',              'R5CW80ABC1D',
        pg_temp.ist_today() - 150, 74999.00,  pg_temp.ist_today() + 580, 'Available', NULL, NULL),
    ('AST-0008', 'Dell UltraSharp 27"',     'Monitor',              'Dell',     'U2723QE',                 'CN0U2723QE01',
        pg_temp.ist_today() - 500, 52000.00,  pg_temp.ist_today() + 595, 'Assigned', 1, NULL),
    ('AST-0009', 'LG 24" Monitor',          'Monitor',              'LG',       '24MP400',                 'LG24MP400-7781',
        pg_temp.ist_today() - 260, 11500.00,  pg_temp.ist_today() + 470, 'Available', NULL, NULL),
    ('AST-0010', 'MacBook Air 13" M2',      'Laptop',               'Apple',    'MacBook Air 13 (M2)',     'FVFH12XYQ6L4',
        pg_temp.ist_today() - 610, 114900.00, pg_temp.ist_today() + 120, 'Assigned', 7, 'Employee exited - asset pending return'),
    ('AST-0011', 'Cisco Catalyst Switch',   'Networking Equipment', 'Cisco',    'Catalyst 1000-24T',       'FOC2419X0AB',
        pg_temp.ist_today() - 1090, 68000.00, pg_temp.ist_today() + 5,   'Available', NULL, 'Office core switch (rack B)'),
    ('AST-0012', 'Netgear Router (old)',    'Networking Equipment', 'Netgear',  'Nighthawk R7000',         'NGR7000-33Z9',
        pg_temp.ist_today() - 1450, 16500.00, pg_temp.ist_today() + 9,   'Retired', NULL, 'Replaced by Cisco switch'),
    ('AST-0013', 'Logitech MX Keys Combo',  'Accessories',          'Logitech', 'MX Keys + MX Master 3S',  'LGMX-2207-KM44',
        pg_temp.ist_today() - 200, 18995.00,  pg_temp.ist_today() + 530, 'Assigned', 6, NULL),
    ('AST-0014', 'Poly Conference Speaker', 'Other',                'Poly',     'Sync 20+',                'POLY-S20-90812',
        pg_temp.ist_today() - 400, 14500.00,  pg_temp.ist_today() + 330, 'Under Maintenance', NULL, 'Bluetooth pairing issue');

-- Assignment history: open rows for current assignments + some past ones.
INSERT INTO asset_assignments (asset_id, employee_id, assigned_at, unassigned_at, notes) VALUES
    (1,  1, NOW() - INTERVAL '410 days', NULL, 'Onboarding'),
    (2,  2, NOW() - INTERVAL '295 days', NULL, 'Onboarding'),
    (3,  4, NOW() - INTERVAL '1000 days', NOW() - INTERVAL '400 days', 'Moved to Operations pool'),
    (3,  3, NOW() - INTERVAL '390 days', NULL, NULL),
    (6,  5, NOW() - INTERVAL '340 days', NULL, 'Field sales'),
    (8,  1, NOW() - INTERVAL '480 days', NULL, NULL),
    (10, 7, NOW() - INTERVAL '600 days', NULL, NULL),
    (13, 6, NOW() - INTERVAL '190 days', NULL, NULL),
    (4,  8, NOW() - INTERVAL '80 days',  NOW() - INTERVAL '20 days', 'Temporary loan'),
    (7,  5, NOW() - INTERVAL '140 days', NOW() - INTERVAL '60 days', 'Replaced by iPhone');

-- -----------------------------------------------------------------------------
-- Subscriptions (10) - all billing cycles, all statuses.
-- The first three match the worked example in the brief
-- (monthly-equivalent ₹22,000 / annual ₹2,64,000 for those three).
-- -----------------------------------------------------------------------------
INSERT INTO subscriptions (subscription_name, service_provider, subscription_category, subscription_cost,
                           billing_cycle, subscription_start_date, next_renewal_date,
                           total_licenses, used_licenses, subscription_status, auto_renewal, notes) VALUES
    ('Google Workspace Business', 'Google',          'Productivity Software',  10000.00, 'Monthly',
        pg_temp.ist_today() - 400, pg_temp.ist_today() + 8,   25, 22, 'Active', TRUE,  'Company email, Drive, Meet'),
    ('GitHub Team',               'GitHub',          'Developer Tools',        24000.00, 'Yearly',
        pg_temp.ist_today() - 340, pg_temp.ist_today() + 25,  20, 12, 'Active', TRUE,  'Source control + Actions'),
    ('AWS Cloud Hosting',         'Amazon Web Services', 'Cloud Infrastructure', 30000.00, 'Quarterly',
        pg_temp.ist_today() - 500, pg_temp.ist_today() + 50,  1,  1,  'Active', TRUE,  'Production + staging (reserved capacity)'),
    ('OpenAI API Platform',       'OpenAI',          'Artificial Intelligence', 15000.00, 'Monthly',
        pg_temp.ist_today() - 200, pg_temp.ist_today() + 3,   10, 4,  'Active', FALSE, 'Document classification pipeline'),
    ('HubSpot Sales Hub',         'HubSpot',         'Other',                  45000.00, 'Quarterly',
        pg_temp.ist_today() - 260, pg_temp.ist_today() + 70,  15, 6,  'Active', TRUE,  'CRM for sales team'),
    ('Jira Software Cloud',       'Atlassian',       'Productivity Software',  42000.00, 'Half-Yearly',
        pg_temp.ist_today() - 170, pg_temp.ist_today() + 14,  30, 26, 'Active', FALSE, 'Project management'),
    ('1Password Business',        '1Password',       'Security',               18000.00, 'Half-Yearly',
        pg_temp.ist_today() - 90,  pg_temp.ist_today() + 92,  30, 27, 'Active', TRUE,  'Password manager'),
    ('payassured-demo.in Domain', 'GoDaddy',         'Domain and Hosting',      1499.00, 'Yearly',
        pg_temp.ist_today() - 700, pg_temp.ist_today() + 30,  1,  1,  'Active', FALSE, 'Marketing site domain'),
    ('Zoom Pro',                  'Zoom',            'Communication',           6500.00, 'Monthly',
        pg_temp.ist_today() - 420, pg_temp.ist_today() - 15,  10, 3,  'Cancelled', FALSE, 'Moved to Google Meet'),
    ('Figma Professional',        'Figma',           'Developer Tools',        36000.00, 'Yearly',
        pg_temp.ist_today() - 400, pg_temp.ist_today() - 35,  5,  2,  'Expired', FALSE, 'Not renewed - evaluate need');

-- Renewal history
-- Calendar-consistent with the renew logic: each row moves the date by exactly one billing cycle.
INSERT INTO subscription_renewals (subscription_id, previous_renewal_date, new_renewal_date, billing_cycle, amount, renewed_at) VALUES
    (1, (pg_temp.ist_today() + 8 - INTERVAL '2 months')::DATE, (pg_temp.ist_today() + 8 - INTERVAL '1 month')::DATE,
        'Monthly', 10000.00, NOW() - INTERVAL '2 months'),
    (1, (pg_temp.ist_today() + 8 - INTERVAL '1 month')::DATE,  pg_temp.ist_today() + 8,
        'Monthly', 10000.00, NOW() - INTERVAL '1 month'),
    (3, (pg_temp.ist_today() + 50 - INTERVAL '3 months')::DATE, pg_temp.ist_today() + 50,
        'Quarterly', 30000.00, NOW() - INTERVAL '41 days'),
    (6, (pg_temp.ist_today() + 14 - INTERVAL '6 months')::DATE, pg_temp.ist_today() + 14,
        'Half-Yearly', 42000.00, NOW() - INTERVAL '170 days');

-- Bonus: monthly technology budget (INR)
INSERT INTO app_settings (key, value) VALUES ('monthly_budget', '80000.00');

COMMIT;
