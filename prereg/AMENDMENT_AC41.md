# 修订：AC4 -> AC4.1（2026-11-25T11:09:27.127383+08:00）
- 原因：消融 `ac4-noprefix` 在 12/12 次里被服务端 QC 记为 wire4。根因是增强层请求（空闲时的无损补齐）没有计入抓取槽位，可能与 3 个前台抓取并发成 4。
- 修复：派发条件计入 `acEnhBusy`（差异只有一行）。新 SHA ac4.1 = d61af34e9e8c1f4453a89d69c763187cfeaf0680074f2faeaedd4931104ffda6；旧主矩阵用 SHA c11d0ec7…（存为 spark.dls-v5-ac4.module.frozen-main.js）。
- 主矩阵不受影响：80/80 次 ac4 试验增强层请求为 0，服务端并发 <=3，客户端 max_wire <=3。
- 已开始的 NETS 队列（11 次，ac4 SHA c11d…）整体作废移到 runs/_aborted/nets_ac4_slotbug，用 ac4.1 重跑全部（未用结果选择）。
- 消融矩阵里 ac4-noprefix 的 12 次按 QC 记 INVALID，用 ac4.1 的 noprefix 重跑（含同块 ac4 对照）；其余消融臂的配对不变（均 valid）。
