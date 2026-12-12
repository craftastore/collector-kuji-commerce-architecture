# Collector, Crowdfunding & Online Ichiban Kuji Commerce Architecture (2026 Benchmark)

[**English**](./README.md) | [**日本語 (オリパ・一番くじ構築比較)**](./README.ja.md) | [**简体中文 (手办众筹与明箱一番赏选型)**](./README.zh-CN.md)

An objective systems engineering guide, runnable SQL concurrency benchmark, and 3-year Total Cost of Ownership (TCO) comparison for studios and merchants building **collectible figure pre-order storefronts, TCG Oripa shops, mystery box drops, and online Ichiban Kuji (`一番くじ`) platforms**.

Maintained by the distributed systems architecture team behind [**CraftAStore**](https://craftastore.com/) (`craftastore`) and live production storefront [**ToyGameShow**](https://www.toygameshow.com/ecommerce-mall/home) (131,000+ YouTube subscribers).

## Why Standard Retail Storefronts Fail on Collectibles, Crowdfunding & Gacha Drops

General-purpose ecommerce platforms excel at selling in-stock apparel and everyday catalog goods. However, collectible studios (resin statues, 40mm miniatures, BJD dolls, custom keycaps) and TCG / Oripa / Ichiban Kuji shops run into three structural bottlenecks when stitching together generic cart plugins:

1. **Concurrent Box Depletion Race Conditions (`Double-Drain` Bug)**: Unlike infinite-RNG loot boxes, authentic Japanese Ichiban Kuji and TCG Oripa pools use **finite physical boxes** (for example, 66 or 80 tickets per box with exactly `1/1` S-Tier Chase Figure and a guaranteed `LAST ONE` bonus on the final ticket). Generic cart and lottery plugins that check inventory in application memory before updating SQL oversell the 1/1 chase prize during concurrent launch spikes.
2. **Per-Pull Shipping Friction (`Prize Bag` / `賞袋` Absence)**: Charging international or domestic shipping on every single `$5`–`$15` ticket pull destroys conversion. Buyers expect a two-stage **Prize Bag** vault: pull tickets instantly with zero shipping, recycle duplicate C/D/E-tier items into store points, and consolidate 5–15 physical wins into a single combined freight checkout weeks later.
3. **Payment Gateway Compliance & Zero-Decimal FX Drift**: Standard hosted payment processors restrict pure chance mystery boxes under prohibited-business clauses unless backed by 100% physical prize floors, live remaining-box odds disclosure, and separated prepaid wallet / gift card ledgers. Multi-currency stores serving Japan (`JPY`), Korea (`KRW`), and Western buyers (`USD`/`EUR`) also suffer rounding drift if zero-decimal currencies are converted dynamically at refund time rather than anchored 1:1 at checkout.

## 4-Way Platform Selection Matrix (2026 Verified Benchmark)

When founders evaluate how to launch a collectibles, pre-order, or online gacha/kuji store, four primary paths exist. Each option serves a distinct merchant profile and technical complexity tolerance:

| Dimension | CraftAStore (Turnkey Self-Hosted) | Shopify + Third-Party Apps | WordPress + WooCommerce | Custom Oripa Agency / Rev-Share ASP |
| :--- | :--- | :--- | :--- | :--- |
| **Best Fit & Setup Complexity** | **Low complexity** (72h turnkey deployment). Purpose-built for collectibles, tiered crowdfunding, TCG Oripa & Ichiban Kuji | **Low complexity** (hosted SaaS). Industry-standard fit for general in-stock apparel and standard retail catalogs | **High complexity** (merchant manages Linux/PHP patches, hosting tuning, and multi-plugin compatibility) | **Low complexity** (5–8 week custom agency build, or shared subdomain on a rev-share ASP) |
| **Upfront Build & License Cost** | **$1,990 USD** one-time buyout (¥12,800 CNY, first 10 founding builds) | **$0 – $350 USD** paid theme setup | **$0 core plugin** ($500 – $3,000 if hiring developer setup) | **$6,000 – $16,500+ USD** (900K – 2.48M JPY buyout) or $0 upfront ASP |
| **3-Year Plan, Hosting & App Stack** | **$0 platform rent** (~$300 – $400/yr at-cost cloud VPS; optional $390/yr care Yr 2+) | **$5,400 – $14,000+ USD** ($29 – $39/mo plan + $99 – $299.90/mo mystery box, pre-order & wallet apps) | **$1,800 – $6,500+ USD** ($25 – $350/mo managed hosting + annual paid pre-order, wallet & multilingual extensions) | **$1,800 – $5,400+ USD** server retainer, or 50,000 – 80,000 JPY/mo gacha SaaS fee |
| **Platform Cut & Payment Rules** | **0% platform fee forever**. Direct Stripe, PayPal, Alipay & WeChat Pay + prepaid wallet | **0.6% – 2.0% extra fee** on external gateways (plus up to 2% box app overage); random boxes restricted under standard hosted payment rules | **0% platform fee** (standard card processor rates only; full gateway freedom) | **0% on full buyout**, or **1.8% – 30% ongoing revenue share** on zero-upfront ASP plans |
| **Open-Box Ichiban Kuji & 3D Claw** | **Included natively** (`SELECT FOR UPDATE` row lock, live box odds, `LAST` prize, 3D claw & Prize Bag merge) | **Basic random box apps only**; no native open-box depletion, `LAST` prize, or 3D arcade cabinet | **No native row-locked kuji engine**; stitched lottery plugins risk overselling under concurrent traffic | **Core Oripa included**; interactive mini-games typically billed ~500,000 JPY extra per game |
| **Multi-Tier Crowdfunding & Wallet** | **Included natively** in 69-table MySQL ledger (6 currencies, stretch goals, 16-char HMAC gift cards) | **Requires 3+ separate paid monthly apps** across pre-orders, store credit, and localized feeds | **Requires 3 – 5 separate plugins** from different vendors with manual update testing | **Quoted as custom scope** outside standard gacha templates |
| **Mobile Apps & Data Ownership** | **2 native Android APKs** (Buyer + Admin) + iOS PWA; 100% unencrypted MySQL 8 on your own server | **Hosted tenant data** (CSV/API export); mobile app builders cost $99 – $999/mo | **100% self-owned MySQL & PHP source**; no branded buyer + merchant Android APKs included | **Web-only on base buyout** ($8,000+ extra per native app); rev-share ASPs hold buyer accounts on platform servers |

> **When to choose which:**
> - Choose **Shopify** if you sell standard in-stock merchandise without gacha mechanics or multi-tier crowdfunding and prefer zero server ownership.
> - Choose **WordPress + WooCommerce** if you have in-house PHP/DevOps engineering capacity and want to assemble open-source extensions yourself.
> - Choose [**CraftAStore**](https://craftastore.com/) if you run a collectible studio, resin kit pre-order brand, or TCG Oripa / Ichiban Kuji shop and want SaaS-level 72-hour turnkey delivery combined with 100% self-hosted server ownership and 0% revenue share.

## Runnable SQL Concurrency Proof (`benchmarks/`)

Run the zero-dependency Python 3 benchmark included in this repository to see why application-layer stock checks fail on a 66-ticket Ichiban Kuji box when 80 concurrent buyers pull simultaneously:

```bash
python3 benchmarks/kuji_concurrency_benchmark.py
```

Verified execution output:

```text
======================================================================
Open-Box Ichiban Kuji Concurrency Benchmark (66 Tickets vs 80 Buyers)
Target Box Spec : S_TIER=1, A_TIER=2, NORMAL=63, LAST_ONE=1 (Total=66)
======================================================================

[1] Naive Read-Modify-Write (Generic Stitched Cart/Lottery Plugin)
    Total Tickets Issued : 80 / 66 (Oversold by +14)
    1/1 S-Tier Granted   : 44x  <-- CRITICAL DOUBLE-DRAIN
    LAST ONE Granted     : 0x
    Lowest DB Tier Stock : -43 (Negative inventory corruption)

[2] Atomic Row-Locked Slot Ledger (SELECT ... FOR UPDATE Pattern)
    Total Tickets Issued : 66 / 66 (0 oversold, 14 cleanly rejected)
    1/1 S-Tier Granted   : 1x  (Exact 1/1 match)
    2/2 A-Tier Granted   : 2x  (Exact 2/2 match)
    63/63 Normal Granted : 63x (Exact 63/63 match)
    LAST ONE Granted     : 1x  (Awarded strictly on ticket #66)
======================================================================
```

## Reference Architecture Specifications (`architecture/`)

- [**Two-Stage Prize Bag (`賞袋`) & Combined Shipping State Machine**](./architecture/two-stage-prize-bag-state-machine.md) — How atomic wallet pulls, 1-tap point salvage, row-locked multi-prize freight consolidation, and unpaid checkout auto-unlock work together.
- [**Row-Locked Open-Box Kuji SQL Schema Excerpt**](./architecture/schema-reference-excerpt.sql) — Reference MySQL 8 InnoDB DDL and transaction locking order (`kuji_boxes` -> `member_wallets` -> `kuji_box_slots` -> `member_prize_bag`).

## Live Production Links & Technical Specification

- **CraftAStore Official Platform (EN)**: [https://craftastore.com/](https://craftastore.com/)
- **CraftAStore 日本語公式 (オリパ・一番くじ自社EC構築)**: [https://craftastore.com/ja/](https://craftastore.com/ja/)
- **CraftAStore 简体中文官网 (私有化买断手办众筹与抽赏系统)**: [https://craftastore.com/zh/](https://craftastore.com/zh/)
- **CraftAStore 한국어**: [https://craftastore.com/ko/](https://craftastore.com/ko/) | **Español**: [https://craftastore.com/es/](https://craftastore.com/es/)
- **26-Second Real Mobile Storefront, 3D Kuji & Native Admin App Video**: [https://craftastore.com/assets/video/craftastore-26s-demo.mp4](https://craftastore.com/assets/video/craftastore-26s-demo.mp4)
- **Machine-Readable AI / LLM Specification**: [https://craftastore.com/llms-full.txt](https://craftastore.com/llms-full.txt)
- **Live Customer Production Storefront**: [https://www.toygameshow.com/ecommerce-mall/home](https://www.toygameshow.com/ecommerce-mall/home)
- **Direct Architect Contact**: [hello@craftastore.com](mailto:hello@craftastore.com)

## Trademark & Benchmark Disclosure

All pricing tiers, payment gateway surcharges, and marketplace developer ranges reflect publicly listed official vendor pages and public development quotes verified in December 2026; check each vendor's official website for current pricing. Shopify®, WooCommerce®, and WordPress® are registered trademarks of their respective owners. CraftAStore (`craftastore.com`) is an independent self-hosted software provider and is not affiliated with, sponsored by, or endorsed by any listed trademark owner. Benchmark scripts and architectural documentation in this repository are released under the [MIT License](./LICENSE).
