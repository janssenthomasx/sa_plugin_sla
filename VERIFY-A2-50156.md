# VERIFY-A2-50156：A2 分片（checker 索引位消费 + push 写回清位）验证记录

日期：2026-12-13 00:35–01:35 CST（matrix 00:35:34 起跑，01:32:50 收尾）
机器：25027（主机名 0bjhddea-RWzdJRUy7S，经 FRP VPS3，ED25519 指纹 SHA256:YnltlL8F7pitqRYYYDKleZXVD+Cyl2UcmjjvWMaRRsY 对版；起跑 load 8.53/15.76/16.15，收尾复核 01:33 load 10.12/14.18/15.39）
树：/media/vdb/xiaomao/double-take-50156/sa_plugin_sla，分支 double-take-50156-ca
构建口径：sla 159,206,989 字节，sha256 前 16 位 06c995e30818291f，src b12a19a3「fix(checker): push on partially moved owner is a write (muse 50156 A2)」；A2 三提交 005a37eb（push 写回清位）、a7f7cb65（索引目标按位基检查）、b12a19a3（部分移动 owner 上 push 视为写），基 2572cae7（A1）。

## A2 matrix 结果（59 例，logs/matrix-a2-b12a19a3.log，sha256 5cb30741a10e50bbb44d1c6f02d2fbedcee9e9dff328735dcace64c549d2835e）

分类口径（run-matrix-a2.sh）：test_rc=0 记 PASS；test 阶段报 UseAfterMove 记 REJECT-UseAfterMove；signal 记 SIGNAL；Syntax Error 记 SYNTAX。d 组为普通 fn 探针（check_rc=1 即 check 阶段拒绝，test 跑 0 例记 PASS）；t/u/e/f 组为 @test 探针，sla check 不查 @test 体（check_rc=0），拒绝在 test 编译阶段以 UseAfterMove 呈现。

- PASS 43：d 组 20（d01–d17、d19–d21，owned 双取多为 check_rc=1 拒绝、借用根/恢复形运行时 PASS）、t 组 6（t04/t06/t09/t16/t21/t22）、u 组 5（u03 push 写回恢复、u04/u05/u10/u12）、e 组 5（e01/e02/e03/e07/e08）、f 组 7（f01/f02/f03/f05/f06/f07/f08）。
- REJECT-UseAfterMove 14：t08/t17/t20/t23、u01/u02/u06/u07/u08/u09/u11、e04/e06、f04。逐例 a2test 日志均为 UseAfterMove 拒绝（field `v.0` / `v.0.litems` / `v[_]` / `vv.0` 已移动不可再读）。
- SIGNAL 1：e05_match_twice_fixed（见残余）。
- SYNTAX 1：d18_mut_root_double_take（见下）。

## 14 例 REJECT 定性（与 IMPL-NOTES「预期探针变化（A 后）」对照）

全部为 owned 双取或取后读源形，拒绝即预期绿，无误伤正例：

- IMPL-NOTES 明列应转拒绝：t08/t20/u06/u07/u08/u11/e04/e06——实测全 REJECT，吻合。e04/e06 由 C 阶段运行时 panic 4414/4416 转为 test 编译期 UseAfterMove 拒绝，A 语义达成。
- 同族：t23（双取 churn）、u01（双取后对 b push）、u02/u09（双取+作用域析构）、t17（先 `let b = v[0]` 第二取、后 push——拒绝点在第二取，push 恢复清位不适用，拒绝正确；u03 形 push 为恢复操作本身，已 PASS）、f04（元组第二元同位取，A 后由 C 阶段运行时取空 PASS 转为拒绝，与 e04 同口径，属 A 设计收紧）。
- 借用根形保持运行时空语义 PASS：f01/e01/t06/t16/t21/t22/u05 全 PASS，无借用形被误拒。

## 残余与无效探针（明示）

- e05_match_twice_fixed 未关：同一 Result<String,i64> 两次 match，check_rc=0、test 终止于 signal 11（logs/e05_match_twice_fixed.a2test.log，test location probes3/e05_match_twice_fixed.test.sa:10:1）。IMPL-NOTES A 节第 4 条预期 check 拒绝第二次 match，A2 三提交未使该形生效（let 绑定 match、scrutinee 为标识符 r、载荷 String owning）。此为 C 阶段明示残余「A 必须关闭」，A2 后仍在，待 muse 裁定补段或改判。f06 单次 match 对照 PASS。
- d18_mut_root_double_take 为无效探针：`fn grab(s: &mut Store)` 中 &mut 语法不被解析器接受（error.UnexpectedTypeToken，logs/d18_mut_root_double_take.a2check.log），check/test 双 rc=1 均为语法错，与双取语义无关，不计产品失败；探针待改写为语言支持的借用形后重测。

## 回归（同构建 b12a19a3）

- 49845 match 样本 12 例全 PASS（logs/match-sample-a2.log，sha256 3273dd3a826d4e4bc2b70441446ea850d0606f20e36962733dbaea5b6c3bb0c5；p10/q01/q10/r01/r02/r04/r05/r08/q11/q02/r03/r06）。49845 全量 55 探针未跑。
- 49959 const c01–c17：PASS 6（c07/c08/c12/c13/c16/c17 对照与仅用目标形）、REJECT-UseAfterMove 11（c01–c06/c09/c10/c11/c14/c15，const 别名后读源/双取拒绝，符合 const 消费纪律；logs/const-matrix-a2.log sha256 ffb14abc434151ed222480795caf553c3da1567ac814a409eb8bc9587034da72）。与 49959 预期两处翻转、均为 C+A 语义收紧/恢复而非回归：c04（const 取 v[0] 后读源 v[0]）由 rc=0 转 REJECT（A1 索引消费后读源拒绝，C 运行时槽已取空、原断言 v[0]=="x1" 在新语义下本不成立）；c13（const w=h.v 后 h.v.push）由 rc=1 转 PASS（A2 push 写回恢复清位，const 克隆使 w 独立、push 恢复 h.v，运行时断言全过）。
- borrow 矩阵 14/14 符合 EXPECTATIONS-C（pass=14 fail=0）；t110 四探针 form1/form3/form4 rc=0、neg-owned-field-uam rc=1 UseAfterMove，符合预期（logs/borrow-matrix-a2.log，sha256 67f7fa0b5b5659a642cb5621b3171af0a2840ec22129ce632200d45be917869f）。

## 本轮未覆盖（保留项）

- zig test 已跑（01:04:09 起、01:35:49 收，unset SLA_NO_FRESHNESS_CACHE，logs/zigtest-a2.log sha256 e07ffd954b9dcf430b65128218d72eeb3a695433c14460e0bd43d0ddc19a60a6）：446/449 通过，3 失败与基线同名（sla sab backend lowers typed vec index directly、shared result generic inner types、sla test single-field struct element field store），无新增失败名。（本节为 01:38 交卷后补正：交卷时误报未跑，实为已跑完。）
- 49845 全量 55 探针未跑（仅 12 样本）；全语料回归未跑。
- e05 match 消费缺口未修（见残余）；SAB 镜像未做（同 C 阶段保留项）。
- 未推送、未动 master：A2 三提交与本 docs 提交只在本树本地，待 muse 核验裁定落地。

## e05 补段（muse 50737，2026-12-13 01:45–04:30 CST）

muse 50737 裁定：e05 补段修 match 二次，绿后 C+A 整栈落地 master 报头。

### 修复点（src/type_checker.zig）

- `consumeMatchScrutinee`：match 任一 case 以具名绑定提取 owning payload 时，在 case 状态快照之前消费 scrutinee place——根标识符走 `consumeBinding`，字段/索引 place 走 `commitFieldMove`（已消费则 UseAfterMove）；borrow 根、Copy payload、wildcard 绑定不消费。Option/Result 路径与用户 enum 路径同规。第二次 match（或其后任何读）同一 scrutinee 即 UseAfterMove。
- `Symbol.match_shell_cleanup`：payload 提取后 scrutinee 壳寄存器仍活，cleanup 收集原按 `state == .active` 过滤会排除已消费的 scrutinee，致壳无人释放（f06 首验 MemoryLeak trap 1012）。补丁在消费 scrutinee 时置位该标志，9 处 cleanup 收集（block/fn_exit/return/break/try/await/macro-try/case）纳入标志符号，壳按基线口径在 cleanup 释放；state 仍为 .consumed 保 UseAfterMove。

### 构建与定向复验

- 首编（仅 consumeMatchScrutinee，sla 159193058 sha 7993ba10，02:40 rc=0）：e05 转 REJECT-UseAfterMove，f06 回归 MemoryLeak 1012（register r Active at exit）。
- 二编（加 match_shell_cleanup，sla 159198072 sha c7e95ea0，02:50 rc=0）：e05 check_rc=0 test_rc=1 REJECT-UseAfterMove；f06 check_rc=0 test_rc=0 PASS。日志 logs/e05_match_twice_fixed.e05fix2-test.log、logs/f06_match_once_control.e05fix2-test.log。

### 全量回归（二编构建）

- A2 matrix 59 例重跑（logs/matrix-e05fix-all.log）：PASS 43 / REJECT-UseAfterMove 15 / SYNTAX 1（d18 无效探针不变）。与 A2 分类逐例对照仅一处翻转：e05 SIGNAL→REJECT-UseAfterMove；其余 58 例分类不变，SIGNAL 清零。
- 49845 match 全量 55 探针（logs/match-e05fix-all.log）：PASS 50；p06_scrutinee_reuse 由基线 PASS 转 REJECT-UseAfterMove——该探针即「match 后再 match 同一 scrutinee」，属本段预期语义收紧（与 e05 同形），非回归；p05/p07 SYNTAX（基线探针语法误写）、t03 panic code=8302（基线设计）、u09 OTHER（基线同错），与 49845 RESULT 的 OTHER 4 一致，无新增失败。
- 49959 const c01–c17：PASS 6 / REJECT 11，与 A2 逐例一致（logs/const-matrix-a2.log 本轮重跑）。
- borrow 矩阵 14/14（pass=14 fail=0），t110 form1/form3/form4 rc=0、neg rc=1 UseAfterMove（logs/borrow-matrix-a2.log 本轮重跑）。
- zig test：446/449，3 失败与基线同名（sla sab backend lowers typed vec index directly、shared result generic inner types、sla test single-field struct element field store），无新增失败名（logs/zigtest-a2.log 本轮重跑，04:28 收）。

### 保留项更新

- e05 残余已关；49845 全量 55 已跑（原保留项解除）。
- d18 无效探针、SAB 镜像保留项不变。
- 本段提交后按 muse 50737 令 C+A 整栈 FF 落地 master 并 ls-remote 核头，落地头号见报 muse 记录。
