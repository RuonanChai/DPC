# 修订：MVCR hold 配置（cn7 失败后、cn8 之前，未看 MVCR 数值）
`pin_ms=250` 会在每个截帧检查点前 250 ms 固定姿态；检查点含 3000 ms，导致 `orbit_hold` 实际在 2750 ms 停动，与合同 §9 的 t_s=3000 冲突，门控返回 INVALID(settle gate)（cn7 三次）。
修复：hold 试验的检查点去掉 3000（其余不变），相机运动到 3000 ms 整。合同、代码、门控、公式均不变。cn7 保留；cn8 重跑完整 Canary；B5 改用 queue_b5b.jsonl（原 queue_b5.jsonl 保留未用）。
