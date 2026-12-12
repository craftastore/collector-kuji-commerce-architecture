-- Reference Architecture Excerpt: Row-Locked Open-Box Ichiban Kuji & Two-Stage Prize Bag
-- Engine: MySQL 8.0+ (InnoDB, utf8mb4)
-- Purpose: Illustrates how production kuji / Oripa engines eliminate concurrent top-prize
--          double-drains and decouple per-pull wallet deduction from consolidated shipping.

CREATE TABLE kuji_boxes (
    box_id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    campaign_code     VARCHAR(64)     NOT NULL,
    box_number        INT UNSIGNED    NOT NULL COMMENT 'Public box index (#01, #02, #03)',
    total_tickets     INT UNSIGNED    NOT NULL,
    remaining_tickets INT UNSIGNED    NOT NULL,
    last_one_sku_id   BIGINT UNSIGNED DEFAULT NULL COMMENT 'Granted atomically when remaining_tickets hits 0',
    box_status        ENUM('QUEUED', 'ACTIVE', 'DEPLETED', 'ARCHIVED') NOT NULL DEFAULT 'QUEUED',
    version_no        BIGINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (box_id),
    UNIQUE KEY uk_campaign_box (campaign_code, box_number),
    KEY idx_campaign_status (campaign_code, box_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE kuji_box_slots (
    slot_id           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    box_id            BIGINT UNSIGNED NOT NULL,
    slot_seq          INT UNSIGNED    NOT NULL COMMENT 'Cryptographically shuffled physical ticket position 1..N',
    tier_code         VARCHAR(16)     NOT NULL COMMENT 'S, A, B, C ... G',
    prize_sku_id      BIGINT UNSIGNED NOT NULL,
    prize_kind        ENUM('PHYSICAL_ITEM', 'WALLET_POINTS', 'DIGITAL_CARD') NOT NULL,
    recycle_points    BIGINT UNSIGNED NOT NULL DEFAULT 0,
    slot_status       ENUM('AVAILABLE', 'CLAIMED') NOT NULL DEFAULT 'AVAILABLE',
    claimed_member_id BIGINT UNSIGNED DEFAULT NULL,
    claimed_tx_id     VARCHAR(64)     DEFAULT NULL,
    claimed_at        DATETIME(3)     DEFAULT NULL,
    PRIMARY KEY (slot_id),
    UNIQUE KEY uk_box_seq (box_id, slot_seq),
    UNIQUE KEY uk_claimed_tx (claimed_tx_id),
    KEY idx_box_avail (box_id, slot_status, slot_seq)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE member_prize_bag (
    bag_item_id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    member_id         BIGINT UNSIGNED NOT NULL,
    source_slot_id    BIGINT UNSIGNED NOT NULL,
    prize_sku_id      BIGINT UNSIGNED NOT NULL,
    weight_grams      INT UNSIGNED    NOT NULL DEFAULT 0,
    recycle_points    BIGINT UNSIGNED NOT NULL DEFAULT 0,
    bag_status        ENUM(
                          'IN_BAG',
                          'LOCKED_FOR_CHECKOUT',
                          'RECYCLED_TO_POINTS',
                          'SHIPPED'
                      ) NOT NULL DEFAULT 'IN_BAG',
    locked_order_no   VARCHAR(64)     DEFAULT NULL,
    lock_expires_at   DATETIME(3)     DEFAULT NULL,
    updated_at        DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
    PRIMARY KEY (bag_item_id),
    UNIQUE KEY uk_source_slot (source_slot_id),
    KEY idx_member_status (member_id, bag_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Reference Transaction Pattern (Executed inside service layer):
-- 1. BEGIN;
-- 2. SELECT box_id, remaining_tickets, last_one_sku_id FROM kuji_boxes
--    WHERE box_id = :boxId AND box_status = 'ACTIVE' FOR UPDATE;
-- 3. SELECT balance_minor FROM member_wallets
--    WHERE member_id = :memberId FOR UPDATE;
-- 4. SELECT slot_id, tier_code, prize_sku_id, prize_kind, recycle_points
--    FROM kuji_box_slots
--    WHERE box_id = :boxId AND slot_status = 'AVAILABLE'
--    ORDER BY slot_seq ASC LIMIT :pullCount FOR UPDATE;
-- 5. Deduct wallet balance atomically, mark claimed kuji_box_slots, insert physical items
--    into member_prize_bag (with $0 shipping at pull time), and if remaining_tickets == 0,
--    insert last_one_sku_id into member_prize_bag and flip box_status = 'DEPLETED'.
-- 6. COMMIT;
