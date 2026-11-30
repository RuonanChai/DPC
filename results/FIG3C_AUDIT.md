# 图 3(c) 中 −31 dB 极端值消失的审计

**结论。** 两个版本只差过滤条件：旧版按 `error == ''`，新版按 `valid == 'True'`。新版只去掉了 6 次无效 trial，没有排除任何有效 trial（脚本复核：被新过滤条件排除的有效 trial 为 0），也没有新增 trial。旧版的 192 次 trial 中去掉这 6 次，剩下的正好是新版的 186 次。

**依据。** 有效性规则来自冻结的评分脚本 `metrics/score_real.py`：没有出现首个可见帧，即判为 `load_failure` 并标为无效。这个脚本和 `metrics/REAL_NETWORK_TRIALS.csv` 与第一版证据包（2026-11-26）逐字节一致（SHA 前缀分别为 76d23bbf 和 6931f86f），并不是为本次修正事后编写的。表 S3 和图 6 一直按这个规则过滤，只有旧版图 3(c) 的绘图脚本漏用了它。

| trial | 臂 | 失败原因 | 请求数 / 失败数 | 首帧 |
|---|---|---|---|---|
| rn4-LAN_WIFI-hobbiton-random_walk-r1-ac4 | DPC | ERR_CONNECTION_REFUSED | 2 / 2 | 无 |
| rn4-LAN_WIFI-hobbiton-random_walk-r2-ac4 | DPC | ERR_CONNECTION_REFUSED | 2 / 2 | 无 |
| rn4-LAN_WIFI-poland-stop_go-r3-ac4 | DPC | ERR_CONNECTION_REFUSED | 2 / 2 | 无 |
| rn4-LAN_WIFI-cozy-random_walk-r1-od | OD | ERR_CONNECTION_REFUSED | 1 / 1 | 无 |
| rn4-LAN_WIFI-cozy-random_walk-r3-od | OD | ERR_CONNECTION_REFUSED | 1 / 1 | 无 |
| rn4-LAN_WIFI-hobbiton-stop_go-r1-od | OD | ERR_CONNECTION_RESET | 1 / 1 | 无 |

**受影响的条件**（DPC − OD，条件中位数，括号内为有效配对数，旧 → 新）：
- hobbiton random-walk：−31.42（3）→ +0.23（1）
- cozy random-walk：+18.80（3）→ −1.05（1）
- hobbiton stop-go：+1.55（3）→ −1.07（2）
- poland stop-go：−0.42（3）→ +0.14（2）

去掉无效 trial 后，有两个条件对 DPC 变得更不利，可见这不是有选择地删除结果。逐 trial 明细见 `results/FIG3C_INVALID_TRIALS.csv` 和 `results/FIG3C_AUDIT.json`。
