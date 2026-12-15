-- =============================================================================
-- Smart IT Asset & Subscription Management System
-- PostgreSQL schema (tested on PostgreSQL 14+)
--
-- Design notes
--   * Enumerations are stored as VARCHAR + CHECK constraints instead of native
--     ENUM types: values stay human-readable, and adding a value is a one-line
--     constraint change rather than an ALTER TYPE migration.
--   * All money is NUMERIC(12,2) (INR). Never FLOAT.
--   * Business invariants are enforced in the database as well as the API, so
--     the data stays consistent even if someone writes to the DB directly.
--   * Re-runnable: drops and recreates everything (safe for local setup only).
-- =============================================================================

SET client_min_messages = warning;

BEGIN;

DROP TABLE IF EXISTS subscription_renewals CASCADE;
DROP TABLE IF EXISTS asset_assignments CASCADE;
DROP TABLE IF EXISTS subscriptions CASCADE;
DROP TABLE IF EXISTS assets CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS app_settings CASCADE;
DROP FUNCTION IF EXISTS set_updated_at() CASCADE;

-- Keeps updated_at correct even for writes that bypass the API.
CREATE FUNCTION set_updated_at() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- -----------------------------------------------------------------------------
-- employees
-- -----------------------------------------------------------------------------
CREATE TABLE employees (
    id                 SERIAL PRIMARY KEY,
    employee_id        VARCHAR(30)  NOT NULL,
    employee_name      VARCHAR(120) NOT NULL,
    email              VARCHAR(255) NOT NULL,
    department         VARCHAR(80)  NOT NULL,
    employment_status  VARCHAR(10)  NOT NULL DEFAULT 'Active',
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_employees_employee_id UNIQUE (employee_id),
    CONSTRAINT uq_employees_email       UNIQUE (email),
    CONSTRAINT ck_employees_status      CHECK (employment_status IN ('Active', 'Inactive')),
    -- emails are normalised to lower case by the API; enforce it here too
    CONSTRAINT ck_employees_email_lower CHECK (email = LOWER(email))
);

CREATE INDEX ix_employees_department ON employees (department);
CREATE INDEX ix_employees_status     ON employees (employment_status);

-- -----------------------------------------------------------------------------
-- assets
-- -----------------------------------------------------------------------------
CREATE TABLE assets (
    id                    SERIAL PRIMARY KEY,
    asset_code            VARCHAR(30)   NOT NULL,
    asset_name            VARCHAR(150)  NOT NULL,
    asset_category        VARCHAR(30)   NOT NULL,
    brand                 VARCHAR(80)   NOT NULL,
    model                 VARCHAR(120)  NOT NULL,
    serial_number         VARCHAR(100)  NOT NULL,
    purchase_date         DATE          NOT NULL,
    purchase_price        NUMERIC(12,2) NOT NULL,
    warranty_expiry_date  DATE          NOT NULL,
    asset_status          VARCHAR(20)   NOT NULL DEFAULT 'Available',
    assigned_employee_id  INTEGER       NULL
        REFERENCES employees (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    notes                 TEXT          NULL,
    created_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ   NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_assets_asset_code    UNIQUE (asset_code),
    CONSTRAINT uq_assets_serial_number UNIQUE (serial_number),
    CONSTRAINT ck_assets_category CHECK (asset_category IN (
        'Laptop', 'Desktop', 'Mobile Phone', 'Monitor',
        'Networking Equipment', 'Accessories', 'Other')),
    CONSTRAINT ck_assets_status CHECK (asset_status IN (
        'Available', 'Assigned', 'Under Maintenance', 'Retired')),
    CONSTRAINT ck_assets_price_positive  CHECK (purchase_price > 0),
    CONSTRAINT ck_assets_warranty_after_purchase CHECK (warranty_expiry_date >= purchase_date),
    -- Core invariant: an asset has an assignee if and only if it is 'Assigned'.
    -- A single nullable FK column also makes "assigned to two employees at once"
    -- structurally impossible.
    CONSTRAINT ck_assets_assignment_consistent CHECK (
        (asset_status = 'Assigned') = (assigned_employee_id IS NOT NULL))
);

CREATE INDEX ix_assets_category          ON assets (asset_category);
CREATE INDEX ix_assets_status            ON assets (asset_status);
CREATE INDEX ix_assets_assigned_employee ON assets (assigned_employee_id);
CREATE INDEX ix_assets_warranty_expiry   ON assets (warranty_expiry_date);
CREATE INDEX ix_assets_purchase_date     ON assets (purchase_date);

-- -----------------------------------------------------------------------------
-- asset_assignments  (bonus: full assignment history / audit trail)
-- -----------------------------------------------------------------------------
CREATE TABLE asset_assignments (
    id             SERIAL PRIMARY KEY,
    asset_id       INTEGER     NOT NULL REFERENCES assets (id)    ON DELETE CASCADE,
    employee_id    INTEGER     NOT NULL REFERENCES employees (id) ON DELETE RESTRICT,
    assigned_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    unassigned_at  TIMESTAMPTZ NULL,
    notes          TEXT        NULL,

    CONSTRAINT ck_assignment_dates CHECK (unassigned_at IS NULL OR unassigned_at >= assigned_at)
);

-- At most one *open* assignment per asset (second line of defence).
CREATE UNIQUE INDEX uq_asset_assignments_open
    ON asset_assignments (asset_id) WHERE unassigned_at IS NULL;
CREATE INDEX ix_asset_assignments_employee ON asset_assignments (employee_id);

-- -----------------------------------------------------------------------------
-- subscriptions
-- -----------------------------------------------------------------------------
CREATE TABLE subscriptions (
    id                       SERIAL PRIMARY KEY,
    subscription_name        VARCHAR(150)  NOT NULL,
    service_provider         VARCHAR(120)  NOT NULL,
    subscription_category    VARCHAR(40)   NOT NULL,
    subscription_cost        NUMERIC(12,2) NOT NULL,
    billing_cycle            VARCHAR(15)   NOT NULL,
    subscription_start_date  DATE          NOT NULL,
    next_renewal_date        DATE          NOT NULL,
    total_licenses           INTEGER       NOT NULL,
    used_licenses            INTEGER       NOT NULL DEFAULT 0,
    subscription_status      VARCHAR(10)   NOT NULL DEFAULT 'Active',
    auto_renewal             BOOLEAN       NOT NULL DEFAULT FALSE,
    notes                    TEXT          NULL,
    created_at               TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at               TIMESTAMPTZ   NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_subscriptions_category CHECK (subscription_category IN (
        'Productivity Software', 'Cloud Infrastructure', 'Artificial Intelligence',
        'Developer Tools', 'Security', 'Domain and Hosting', 'Communication', 'Other')),
    CONSTRAINT ck_subscriptions_billing_cycle CHECK (billing_cycle IN (
        'Monthly', 'Quarterly', 'Half-Yearly', 'Yearly')),
    CONSTRAINT ck_subscriptions_status CHECK (subscription_status IN (
        'Active', 'Expired', 'Cancelled')),
    CONSTRAINT ck_subscriptions_cost_positive     CHECK (subscription_cost > 0),
    CONSTRAINT ck_subscriptions_licenses_positive CHECK (total_licenses > 0),
    CONSTRAINT ck_subscriptions_used_range        CHECK (used_licenses >= 0 AND used_licenses <= total_licenses),
    CONSTRAINT ck_subscriptions_renewal_after_start CHECK (next_renewal_date >= subscription_start_date)
);

CREATE INDEX ix_subscriptions_status        ON subscriptions (subscription_status);
CREATE INDEX ix_subscriptions_billing_cycle ON subscriptions (billing_cycle);
CREATE INDEX ix_subscriptions_category      ON subscriptions (subscription_category);
CREATE INDEX ix_subscriptions_provider      ON subscriptions (service_provider);
-- dashboard query: active subscriptions ordered/filtered by renewal date
CREATE INDEX ix_subscriptions_status_renewal ON subscriptions (subscription_status, next_renewal_date);

-- -----------------------------------------------------------------------------
-- subscription_renewals  (bonus: renewal history)
-- -----------------------------------------------------------------------------
CREATE TABLE subscription_renewals (
    id                     SERIAL PRIMARY KEY,
    subscription_id        INTEGER       NOT NULL REFERENCES subscriptions (id) ON DELETE CASCADE,
    previous_renewal_date  DATE          NOT NULL,
    new_renewal_date       DATE          NOT NULL,
    billing_cycle          VARCHAR(15)   NOT NULL,
    amount                 NUMERIC(12,2) NOT NULL,
    renewed_at             TIMESTAMPTZ   NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_renewals_dates  CHECK (new_renewal_date > previous_renewal_date),
    CONSTRAINT ck_renewals_amount CHECK (amount > 0)
);

CREATE INDEX ix_subscription_renewals_subscription ON subscription_renewals (subscription_id);

-- -----------------------------------------------------------------------------
-- app_settings  (bonus: monthly technology budget, key/value store)
-- -----------------------------------------------------------------------------
CREATE TABLE app_settings (
    key         VARCHAR(60)  PRIMARY KEY,
    value       VARCHAR(255) NOT NULL,
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- updated_at triggers
CREATE TRIGGER trg_employees_updated_at     BEFORE UPDATE ON employees     FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_assets_updated_at        BEFORE UPDATE ON assets        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_subscriptions_updated_at BEFORE UPDATE ON subscriptions FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_app_settings_updated_at  BEFORE UPDATE ON app_settings  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

COMMIT;
