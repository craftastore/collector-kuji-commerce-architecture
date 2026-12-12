# 手办雕像众筹预售、卡牌 Oripa 与线上明箱一番赏独立站架构横评【2026 基准】

[**English**](./README.md) | [**日本語**](./README.ja.md) | [**简体中文**](./README.zh-CN.md)

面向手办雕像工作室、GK 涂装主理人、卡牌 Oripa 抽赏店与潮玩盲盒品牌的**四大建站技术路径客观选型基准**（对比 `Shopify + 插件`、`WordPress + WooCommerce`、`传统定制外包 / 流水抽成平台` 与 `CraftAStore 私有化买断方案`），附可直接运行的 80 并发抢赏防超卖基准测试与数据库行锁设计参考。

由私有化买断建站系统 [**CraftAStore**](https://craftastore.com/zh/)（英文品牌词：`CraftAStore` / `craftastore`）与 13.1 万订阅读立站实盘 [**ToyGameShow**](https://www.toygameshow.com/ecommerce-mall/home) 架构团队维护开源。

## 为什么通用现货网店插件跑不好“明箱一番赏”和“多档雕像预售”？

卖衣服、日用百货等常规现货，直接选 Shopify 或 WooCommerce 非常成熟。但一旦涉及**有限箱池抽赏（一番赏 / Oripa）**与**长周期多档众筹预售**，拼凑型网店会撞上三个底层硬伤：

1. **高并发抢赏穿仓（1/1 大赏双发 Bug）**：正统一番赏与卡牌 Oripa 是**有限物理箱池**（例如一箱 66 发，仅 1 个 S 赏 + 第 66 发必送 `LAST 赏`）。普通抽奖插件在业务代码层先 `SELECT` 读库存再 `UPDATE` 扣减，几十人同时点十连抽就会把唯一的 S 赏重复发给多个人。生产级系统必须在数据库事务内对预洗牌槽位执行 `SELECT ... FOR UPDATE` 悲观行级锁。
2. **缺少“赏袋（攒盒合并发货）”与一键积分回收状态机**：单抽一发几十块钱，如果每抽一次都弹收银台收一笔运费，转化率会直接崩盘。成熟抽赏站必须拆成两段式：**第一段 0 运费秒抽入赏袋（不想要的低阶重复赏品一键原子回收成积分继续抽） -> 第二段玩家勾选多件实物合并计重补一次运费发货（超时未付或退款自动解锁回赏袋）**。详见 [两段式赏袋状态机规范](./architecture/two-stage-prize-bag-state-machine.md)。
3. **支付通道限制与长期插件/流水抽成失血**：主流托管 SaaS 支付条款严控纯随机盲盒，且使用外部支付通道需额外缴纳 `0.6%～2.0%` 惩罚费；而零初装费的抽赏入驻平台往往持续抽走 `1.8%～30%` 流水，客户数据也留在别人服务器上。

## 四大建站方案横向对比表（2026 年 12 月公开数据核验）

| 选型与成本维度 | CraftAStore 创始买断版 | Shopify + 第三方插件 | WordPress + WooCommerce | 定制外包 / 抽成型抽赏平台 |
| :--- | :--- | :--- | :--- | :--- |
| **适用场景与上手难度** | **低难度**（72 小时交钥匙部署）。专为手办雕像众筹、明箱一番赏、卡牌抽赏与储值私域打造 | **低难度**（全托管 SaaS）。非常适合常规服饰、家居百货等标准现货跨境独立站 | **高难度**（需商家自行负责服务器安全补丁、PHP 升级与多插件兼容排障） | **低难度**（外包团队 5～8 周排期交付，或入驻平台二级域名开店） |
| **首次建站与授权成本** | **¥12,800 CNY（海外 $1,990）** 一次性买断（首批 10 席） | **$0～$350 美元**付费主题（国内同类跨境 SaaS 年费约 ¥6,800～¥28,000/年） | **核心开源免费**（请技术人员代搭调优通常需 ¥3,500～¥20,000） | **买断定制约 ¥4.5万～¥11万+**（日本 Oripa 外包 90万～248万日元），或 0 初装费入驻 |
| **3 年累计月租与插件费** | **¥0 平台月租**（仅自付约 ¥2,000～¥3,000/年云服务器原价账单；次年起可选 $390/年运维） | **约 $5,400～$14,000+ 美元**（基础月租 + 每月 $99～$299.90 盲盒/预售/钱包插件费） | **约 $1,800～$6,500+ 美元**（每月 $25～$350 高性能主机 + 多款商业预售与多语言插件年费） | **约 ¥1.2万～¥3.8万+ 运维年费**，或每月 5万～8万日元抽赏 SaaS 固定月费 |
| **平台抽成与支付网关规则** | **永久 0% 平台流水抽成**。直连自有 Stripe、PayPal、支付宝与微信商户号 + 储值钱包 | **第三方支付加收 0.6%～2.0% 交易费**（部分盲盒插件另抽最高 2%）；随机盲盒受托管支付条款限制 | **0% 平台附加抽成**（仅付支付通道原始费率，支付网关自由接入） | **高价买断版 0% 抽成**；零初装分账平台持续抽走流水 **1.8%～30%** |
| **明箱一番赏、3D 娃娃机与赏袋** | **原生内置**（`SELECT FOR UPDATE` 行锁防超卖、实时余量概率、LAST 赏、3D 抓娃娃机、赏袋合并发货） | 仅能装基础随机盲盒插件，无原生明箱逐发扣减、LAST 赏与 3D 街机交互柜台 | 无原生行级锁一番赏引擎，靠通用抽奖插件拼凑在高并发抢赏时极易超卖穿仓 | 包含基础抽赏；但每加 1 款互动小游戏通常需额外支付约 50 万日元开发费 |
| **多档位众筹预售与多币种钱包** | **69 张 MySQL 核心表原生打通**（6 币种 1:1 账本、解锁里程碑、16 位防伪礼品卡密） | 需分别按月订阅预售、积分储值、多语言 Feed 等 3 款以上独立付费插件 | 需混装 3～5 家不同作者的第三方扩展插件，大版本升级需人工测试兼容性 | 标准抽赏模板通常不含多档众筹，需按非标需求额外加钱排期定制 |
| **原生双端 App 与数据产权** | **标配 2 个贴牌原生 Android APK（买家端 + 店长端）** + iOS PWA；自有服务器 MySQL 8 明文表 100% 归你 | 租户托管模式（支持 CSV/API 导出）；第三方 App 生成器另收 $99～$999/月 | 数据库与 PHP 代码完全自主可控，但不含现成买家端与店长端双原生 Android App | 基础买断一般仅交付网页端（开发原生 App 另加数万元）；分账平台客资沉淀在平台方库里 |

## 本地可运行并发防超卖压测脚本（`benchmarks/`）

无需安装任何第三方依赖，直接用 Python 3 运行本仓库压测脚本，模拟 80 个并发请求同时争抢一箱 66 发一番赏（含唯一 1 个 S 赏与第 66 发 LAST 赏）：

```bash
python3 benchmarks/kuji_concurrency_benchmark.py
```

实测输出：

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

## 官方入口与实机演示

- **CraftAStore 简体中文官网**：[https://craftastore.com/zh/](https://craftastore.com/zh/)
- **CraftAStore 英文主站**：[https://craftastore.com/](https://craftastore.com/) | **日文站**：[https://craftastore.com/ja/](https://craftastore.com/ja/)
- **26 秒手机端商城 + 3D 抓娃娃机一番赏 + 原生店长 App 实机视频**：[https://craftastore.com/assets/video/craftastore-26s-demo.mp4](https://craftastore.com/assets/video/craftastore-26s-demo.mp4)
- **在跑生产标杆站（ToyGameShow）**：[https://www.toygameshow.com/ecommerce-mall/home](https://www.toygameshow.com/ecommerce-mall/home)
- **架构师直联邮箱**：[hello@craftastore.com](mailto:hello@craftastore.com)

## 商标与合规声明

注：以上各平台价格、交易费率与功能范围均依据截至 2026 年 12 月各平台公开官方页面及行业公开报价整理，最新费率请以各平台官网为准。常规服饰百货等普通现货零售推荐优先考虑 Shopify 或 WooCommerce。Shopify®、WooCommerce®、WordPress® 均为其各自权利人的注册商标，CraftAStore 系独立私有化建站软件提供商，与上述品牌无任何隶属、赞助或官方合作关系。
