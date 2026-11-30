# QC 修订 A1（Smoke1 打分 v1 之后、任何新试验之前）
1. `max_wire`：被浏览器自行取消并重发的 Range（server 记 aborted）与重发在服务端会短暂重叠，OD 在 Coit 上因此被记成 4；应用侧 fetch 并发仍 <=3。改为不计被取消的请求（原值保留为 max_wire_raw）。两臂同规则。
2. 主线程在整个 [cp-100,cp) 窗口停顿时没有合格帧：改为用户此刻仍看到的画面（上一时刻截帧，否则背景色）。两臂同规则；受影响时刻写入 stale_cps。
看过 v1 输出后修订，故 Smoke1 的判定两个版本都报告（results/smoke1_TRIALS.scorev1.csv）。

# 修订 A2（Smoke2 之前）：参考图
256 页上限使 Coit 参考在两次运行间只有 27–33 dB 一致（页换入换出，missing>0）。Coit、Poland 参考改为 512 页、missing=0 的 ref-c（同冻结 Spark、同原始资产）；Cozy、Hobbiton 仍用 ref-a（未触顶）。对所有臂同规则，离线重算，不改任何试验。
# 修订 A3：姿态固定提前量 100 -> 250 ms（截帧窗口仍是最后 100 ms）。理由：random_walk 每帧瞬移，100 ms 内深度排序来不及完成时截帧测到的是排序竞争而不是数据驻留（analysis/sortlag.py）。两臂同规则；100 ms 版本数据（smoke1、diag2–4）保留。
