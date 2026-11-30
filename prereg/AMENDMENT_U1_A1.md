# AMENDMENT U1-A1 (before any uc/U1/U0/RN2 trial existed; 2026-11-25T15:53:29.741827+08:00)

Found by re-reading fork/build_ac4.py: PREREG_U1 said the rac4-od/strict/partial/progs-adapt arms have "every AC feature off". That was not true.

1. CODE CHANGE: `pipeline` (renderer does not await updateLodTrees) was still on. The four rac4-* arms now set "pipeline":false.
2. NOT REMOVABLE BY CONFIG, hence "every AC feature off" is withdrawn. These stay on in all rac4-* arms:
   - streamed fetch with per-block decode during arrival (prefix:false only delays the commit until the whole chunk is decoded);
   - display gating code path, inactive because fastMs=1e9;
   - the base layer alone is committed first; the enhancement layer is fetched when idle (RAC4 file layout).
   Consequence: rac4-od - od = asset layout + streamed block decode, NOT asset alone. ac4 - rac4-od = prefix commit + one-RTT start + no-store + warm-up + early slot + commit pacing + pipelined LoD update. The split favours the rac4-od side, so the "mechanism" share is a lower estimate and the "asset" share an upper estimate. This wording must be used in every table.
3. noStore:false in rac4-* reproduces Spark's default cache mode; od uses the same.
4. ONE primary endpoint: paired AUC-PSNR 0.5-10 s. Q10, E2E_Q10, FV, 5 s PSNR are secondary. (PREREG_U1 listed several as primary.)
5. `progs-adapt` is an adaptation written by us. Its contribution order is an opacity x area proxy with no training views, no octree and no frustum cull; a weak result says nothing about native PRoGS. SGSS has no adapted arm.
6. cn8 reuses the cn7 hold reference (same page_v3 sha, same poses); it is a reference capture, not a canary PASS.

arms_ext.json sha256 before 81889c49072dbe44d4cb7e271e8ae288af370cb257be390dd4b9d8e396d8cf78
arms_ext.json sha256 after  14327afb5c083a9c1519f4867efad34c82ba2c67613130e6da249529f8e28da9
