/*
 * AI-Powered Mission-Critical Grocery Retail Systems
 * Script: 001_create_retail_schema.sql
 * Database: Oracle Database 26ai
 * Purpose: Create core retail pricing tables and integrity constraints.
 */

-- ============================================================
-- 1. Retail stores
-- ============================================================

CREATE TABLE stores (
    store_id        VARCHAR2(10) NOT NULL,
    store_name      VARCHAR2(100) NOT NULL,
    province        VARCHAR2(2) NOT NULL,
    is_active       CHAR(1) DEFAULT 'Y' NOT NULL,
    created_at      TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,

    CONSTRAINT pk_stores PRIMARY KEY (store_id),
    CONSTRAINT chk_store_active CHECK (is_active IN ('Y', 'N'))
);

-- ============================================================
-- 2. Product master
-- ============================================================

CREATE TABLE products (
    sku             VARCHAR2(20) NOT NULL,
    product_name    VARCHAR2(150) NOT NULL,
    category        VARCHAR2(50) NOT NULL,
    is_active       CHAR(1) DEFAULT 'Y' NOT NULL,
    created_at      TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,

    CONSTRAINT pk_products PRIMARY KEY (sku),
    CONSTRAINT chk_product_active CHECK (is_active IN ('Y', 'N'))
);

-- ============================================================
-- 3. Store-specific product pricing
-- ============================================================

CREATE TABLE product_prices (
    store_id           VARCHAR2(10) NOT NULL,
    sku                VARCHAR2(20) NOT NULL,
    regular_price      NUMBER(10,2) NOT NULL,
    promotional_price  NUMBER(10,2) NOT NULL,
    currency           CHAR(3) DEFAULT 'CAD' NOT NULL,
    updated_at         TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,

    CONSTRAINT pk_product_prices
        PRIMARY KEY (store_id, sku),

    CONSTRAINT fk_prices_store
        FOREIGN KEY (store_id) REFERENCES stores(store_id),

    CONSTRAINT fk_prices_product
        FOREIGN KEY (sku) REFERENCES products(sku),

    CONSTRAINT chk_regular_price
        CHECK (regular_price > 0),

    CONSTRAINT chk_promotional_price
        CHECK (promotional_price > 0
            AND promotional_price <= regular_price),

    CONSTRAINT chk_price_currency
        CHECK (currency = 'CAD')
);