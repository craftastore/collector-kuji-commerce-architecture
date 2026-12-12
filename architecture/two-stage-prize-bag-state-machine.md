# Two-Stage Prize Bag (`賞袋`) & Combined Shipping State Machine

Standard single-stage ecommerce carts charge shipping on every checkout. That model breaks online Ichiban Kuji, TCG Oripa, and blind-box drops: a collector pulling five single tickets across two days will abandon the store if billed international freight five separate times.

Production gacha and kuji storefronts separate **Stage 1 (Ticket Pull & Instant Reveal)** from **Stage 2 (Consolidated Shipping Settlement)**.

## Stage 1: Zero-Freight Atomic Pull
1. **Row-Locked Deduction**: Deduct prepaid wallet balance or store points under an idempotent request key (`claimed_tx_id`).
2. **Physical Box Depletion**: Lock and claim `1..N` pre-shuffled slots (`SELECT ... FOR UPDATE`) from the selected active box (`#01`, `#02`, or `#03`).
3. **Instant Asset Routing**:
   - **Virtual Points / Store Credit**: Credited atomically back to the buyer's wallet ledger in the same SQL transaction.
   - **Digital Collector Cards**: Credited to the buyer's card vault (eligible for set-completion physical statue redemption).
   - **Physical Figures / Cards**: Inserted into `member_prize_bag` with status `IN_BAG` and `$0` freight charged at pull time.
   - **`LAST ONE` Trigger**: If `remaining_tickets` transitions from `> 0` to `0`, the box's bonus `last_one_sku_id` is atomically granted to the same buyer's Prize Bag.

## Stage 2: Salvage or Consolidated Checkout
From their **Prize Bag (`賞袋`)**, a collector can take two paths for any `IN_BAG` item:

- **Path A — Instant Point Salvage (`IN_BAG -> RECYCLED_TO_POINTS`)**: Unwanted lower-tier duplicates can be recycled in one tap into store points inside an atomic row-locked swap, fueling another pull without manual customer support tickets.
- **Path B — Multi-Item Combined Shipping (`IN_BAG -> LOCKED_FOR_CHECKOUT -> SHIPPED`)**:
  1. Buyer selects `1..K` physical prizes sitting in `IN_BAG` (even across multiple boxes or days).
  2. Selected rows transition atomically to `LOCKED_FOR_CHECKOUT` bound to a formal store shipping order (`locked_order_no`), summing combined package weight against the destination country freight table.
  3. **Safety Rollback Guarantee**: If the buyer closes the shipping payment window, times out, or receives an order cancellation/refund, a deterministic webhook/cron transition reverts all bound rows from `LOCKED_FOR_CHECKOUT` back to `IN_BAG` so prizes are never lost in limbo.

## Production Reference Implementation
This exact two-stage state machine runs in production on [ToyGameShow](https://www.toygameshow.com/ecommerce-mall/home) and ships turnkey inside [CraftAStore](https://craftastore.com/) (`v9.6.0`).
