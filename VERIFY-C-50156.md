# VERIFY-C-50156：C 分片（codegen 索引 take/replace）验证记录

日期：2026-12-12 21:31–21:33 CST
机器：25027（主机名 0bjhddea-RWzdJRUy7S，经 FRP VPS3，ED25519 指纹 SHA256:YnltlL8F7pitqRYYYDKleZXVD+Cyl2UcmjjvWMaRRsY 对版；构建/跑测时 load 约 11）
树：/media/vdb/xiaomao/double-take-50156/sa_plugin_sla，分支 double-take-50156-ca
C 提交：086785ec「fix(codegen): index take/replace for Vec/GrowVec whole-element places (muse 50156 C)」，基 a7e8f7f6（master）+ a802ab27（IMPL-NOTES）；改动仅 src/codegen.zig +321/-60。该提交由 wip 提交 46c5d72d amend 而来，仅改提交信息，tree 哈希 0e1a535c138fafc9747d1ec066dcc6b29dbda680 amend 前后一致。

## 构建口径

- 命令：/media/vdb/xiaomao/double-take-50156/build-own.sh（HOME、TMPDIR、zig 全局/本地缓存均钉在 /media/vdb/xiaomao/double-take-50156 下），从已提交树 46c5d72d（amend 前）干净重建。
- 结果：build rc=0；sla 159,199,650 字节，sha256 9ed4f2b2cee0b6e32e175f29ca785ce073f33384cef0b71a4d12e0cfb18f408d。
- 与上轮（21:23）自有 sla 逐字节一致（同字节数、同 sha），坐实上轮 matrix4.log 证据对应的就是已提交 C 树。
- 构建日志：logs/build-own.log（sha256 46145889883e391231a1bae89775b84b09266731b41898c9d9206c00e71ed6e8）；上轮构建日志另存 logs/build-own-pre-r5.log。

## 矩阵结果（round5，本轮新跑，旧 matrix3.log/matrix4.log 未覆盖）

matrix3（e 组，logs/matrix3-round5.log，sha256 325955ac279624a5425c54deecafbf920ee4be055efcfe89ef5e9edd6e548a28；逐探针日志 *.check-r5.log / *.test-r5.log）：

- e01_borrowed_index_double_take：check_rc=0 test_rc=0 PASS
- e02_single_aggregate_take_control：PASS
- e03_aggregate_distinct_index_control：PASS
- e04_aggregate_double_take_minim：check_rc=0 test_rc=1 FAIL，panic code=4414（预期内，见下）
- e05_match_twice_fixed：check_rc=0 test_rc=1 FAIL，terminated by signal 11（A 域残余，见下）
- e06_let_double_take_drop_churn：check_rc=0 test_rc=1 FAIL，panic code=4416（预期内，见下）
- e07_branch_single_take_control：PASS
- e08_structlit_single_take_control：PASS

matrix4（f 组，logs/matrix4-round5.log，sha256 6aa35429d835cefa77fd75622bea1fe288e5a64c27985670a91bf27d0d7bce44）：

- f01_borrowed_index_distinct：PASS
- f02_tuple_format_only：PASS
- f03_tuple_single_entry_take：PASS
- f04_tuple_double_entry_take：PASS
- f05_let_then_tuple：PASS
- f06_match_once_control：PASS
- f07_branch_format_only：PASS
- f08_index_take_then_src_drop_scope：PASS

## 与 IMPL-NOTES 预期表对照（「预期探针变化（C 后、A 前）」）

全部吻合，无预期外红项，本轮未产生修复提交：

- e02/e03/e07/e08/f03 崩溃→PASS：实测全 PASS。
- f01/e01 借用根双取 FAIL→PASS：实测全 PASS。
- f02/f05/f07/f08 对照保持 PASS：实测全 PASS。
- f04 同位双取入元组期望 p.1 空→PASS：实测 PASS。
- e04 期望 panic 4414 失败（L2 语义，A 后改 check 拒绝）：实测 panic code=4414，预期内。
- e06 期望 panic 4416 失败（预期内，A 后 check 拒绝）：实测 panic code=4416，预期内。

## 预期内失败与残余（明示）

- e04/e06：C 后第二次取空触发探针自带 panic（4414/4416），属 L2 语义面，A（checker 消费索引位）后应转 check 阶段 UseAfterMove 拒绝。C 阶段不视为回归。
- e05（同一 Result 两次 match）：C 未接线 match 载荷提取点（IMPL-NOTES C 节接线清单不含 match；match scrutinee 消费属 A 节第 4 条 checker 改动），C 后仍 signal 11，与基线一致、未恶化。A 落地后应转 check 拒绝第二次 match。此为 C 阶段明示残余，A 必须关闭。

## 本轮未覆盖（保留项）

- SAB 镜像（sab_codegen）未做：本步范围为 C 文本后端收尾；IMPL-NOTES 记为 C 文本绿后镜像，待后续段。
- u/t L2 组探针本轮未重跑：本轮只跑 e/f 两组（matrix3/matrix4）。
- zig test 与全语料回归本轮未跑：待 A 后或 muse 排段时同名对比。
- 未推送、未动 master：提交只在本树本地（086785ec + 本 docs 提交）。
