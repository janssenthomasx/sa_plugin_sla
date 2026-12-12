# IMPL-NOTES-50156：C+A 实施笔记（muse 50211 裁定）

日期：2026-12-12 20:4x CST
场地：25027（FRP VPS3，指纹 SHA256:YnltlL8F7pitqRYYYDKleZXVD+Cyl2UcmjjvWMaRRsY 对版）
树：/media/vdb/xiaomao/double-take-50156/sa_plugin_sla，分支 double-take-50156-ca @ a7e8f7f6 起
定层：LAYERing 见 LAYERING-50156.md（L1 聚合/分支浅移崩溃；L2 checker 不消费索引位）

## 现行机制（真实读码）

- 索引读：codegen.zig genVecIndexRead（21570）经 genLoadSlotValue（17707）浅载槽位字（String/Vec/结构体元槽位均为一字句柄/记录指针）；inline-POD 元已物化新记录、Copy 小结构体已拷贝，均安全，不在 take 范围。
- 克隆转移点：cloneBorrowedHandleFieldValue（15359）对 field/index 提取在所有权转移点深克隆；调用点：call 实参（16071）、let（18340/18476）、const（18936/19004）、assign（19329）、return（19485）。聚合字面量（genTupleLiteralInto 20590、genStructLiteralInto 20079、genArrayLiteralInto、genEnumLiteralInto）与分支尾值（genBlockTailValueStore 12985 / genBlockTailValueInto 12939）不调用克隆——浅存别名源槽，L1 崩溃根源。let 上下文因克隆而安全（e06/f05/f08 对照通）。
- 字段 take 现行：checker consumeLetPlace（type_checker.zig 2828）对借用根+含索引段的 field 提取记 take_replace_src；codegen emitTakeReplaceSourceNull（codegen.zig 2365）把空 String/Vec 写回源槽，其 index 臂已能算 Vec 槽地址（genVecOwnerReceiver+Vec_ptr+mul slot size），但空值只支持 String/Vec 两形。
- checker 位追踪：placeOfExpr（724）已把 v[i] 建模为 segs=["0"]（const）或 ["*"]（变量索引，fieldPlacesOverlap 中 * 与一切重叠）；读侧守卫已通用：field 读（11304）与 index 读（11573）均以 fieldPlaceConsumed 拒绝已消费位。缺口只在转移侧：consumeAggregatePlace（2757）对 index_expr 显式豁免 Vec/GrowVec（仅 array 元消费），且借用根在该函数被拒（BorrowUseAfterInvalidation）而非 take；consumeLetPlace 的 take 形 valueAssignableToBorrowedFieldTake（2855）只认 field_expr，纯索引整元 v[i] 两头落空。
- match：checkExpr match 臂（14144）查 scrutinee 后逐 case 恢复 saved_states，未消费 scrutinee；try_expr（14350 附近）已有 consumeBinding 先例。
- assign 写回已清位：clearFieldMovesForPlace 调用点 10466/10609（赋值 reinitialize），索引位同路受益（u03/u10 恢复形）。

## C：codegen 真 take/replace（治 L1）

文件：src/codegen.zig（文本后端）；src/sab_codegen.zig 镜像（cloneBorrowedHandleFieldValue 8751 及聚合路径，C 文本绿后镜像）。

新增：
1. `indexTakeQualifies(expr) bool`：expr 为 index_expr、目标为 Vec/GrowVec（vecLikeElementType）、元类型 owning 且可造空值：String、Vec、GrowVec、含句柄结构体（structDeclForType!=null 且 typeContainsOwningHandles）、（递归）含句柄元组/数组/枚举若空值可造。inline-POD、Copy、原始类型、HashMap/BTreeMap/VecDeque 索引不 qualify（后三者记残余）。
2. `genEmptyValueReg(ty) ?reg`：String→STRING_BUF_NEW；Vec→VEC_NEW；GrowVec→对应 NEW 宏（实施时现核宏名）；结构体→alloc structSize 后逐字段递归存空值；元组→alloc 后逐元存空值；数组→alloc 后逐元存空值；枚举/Option/Result→alloc 后 tag=首变体、载荷存空值；原始→0。不可造返回 null（take 不适用，退克隆保健全）。
3. `emitIndexTakeNull(idx, hoisted)`：复用 emitTakeReplaceSourceNull 的 index 臂槽址计算（genVecOwnerReceiver、Vec_ptr/GrowVec_ptr、mul vecElementSlotSize、ptr_add），把 genEmptyValueReg 的空值以 u64 存回槽+0，退役临时，emitForgetMovedValue 空值寄存器（所有权入槽）。emitTakeReplaceSourceNull 的 index 臂改调此逻辑以支持结构体元（现只 String/Vec）。

转移点接线（浅载值已入目标后清源槽；只读上下文不 take）：
- cloneBorrowedHandleFieldValue：签名加 hoisted_allocs；index 形 qualify 时不克隆、保留浅载寄存器并 emitIndexTakeNull 后返回之（field 形不变）。调用点 16071/18340/18476/18936/19004/19329/19485 同步传参。注意 let 站点已有 takeReplaceSrc 分支优先，index take 与之互斥（checker 侧 field take 只记 field 形）。
- genTupleLiteralInto（20590）：每元 store 与退役后，elem qualify 则 emitIndexTakeNull。
- genStructLiteralInto（20079）：direct/move 臂与 update 臂 store 后同上（deepCopy 臂为 Copy 形不 qualify）。
- genArrayLiteralInto / genEnumLiteralInto / Option·Result 构造载荷：store/载荷退役后同上（按可达性接线，探针未覆盖处在 RESULT 标注）。
- genBlockTailValueStore（12985）与 genBlockTailValueInto（12939）：尾值 store 后，value_expr qualify 则 emitIndexTakeNull（分支内清槽，e07 形）。
- SAB 镜像：sab_codegen 同名克隆点与聚合/尾值路径同法（槽址与空值以 SAB 指令表达；若 SAB 无现成槽址助手，记残余并在 RESULT 明示）。

预期探针变化（C 后、A 前）：
- e02/e03/e07/e08/f03：崩溃→PASS（单取清槽，源析构只释空值）。
- e04/f04（同位双取入元组）：崩溃→运行时第二次取空（f04 期望 p.1 空→PASS；e04 期望 p.1=="a1"→panic 4414 失败，属 L2 语义，A 后应改 check 拒绝）。
- f02/f05/f07/f08 对照：保持 PASS（f05 let 取清槽后 a 入元组仍通；f08 源作用域析构释空值）。
- e06（let 双取+读源，克隆语义期望）：C 后第二次取空→panic 4416 失败（预期内，A 后 check 拒绝）。
- f01/e01（借用根双取，期望第二次空）：FAIL→PASS。
- u06/u07/u08/u11/u04/t08/t20（L2 组）：C 后源变空，多转为 PASS 或 panic 码变化；A 后 owned 形应转 check 拒绝（UseAfterMove），借用形保持运行时空语义。

## A：checker 消费索引位 + match 消费 scrutinee（治 L2）

文件：src/type_checker.zig。

1. consumeAggregatePlace（2757）：删除 Vec/GrowVec index 豁免——index 位与 array 元同等消费（placeOfExpr 已给 segs）。借用根分支：index 整元形（及含索引段位）不再 BorrowUseAfterInvalidation，改走 take（不记消费、记 take_replace_src 供 codegen 识别；codegen C 按形 take，标注作一致性与 SAB 用）。纯 field 位借用根维持现行拒绝（V12 纪律不动）。
2. consumeLetPlace（2828）：take 形扩展至纯索引整元 v[i]（valueAssignableToBorrowedFieldTake 增 index_expr 形，或新增 indexTakeShape 判据：index_expr+owning 元+placeHasIndexSeg+未消费+无活借用+根借用→take）；owned 根落 consumeAggregatePlace 消费。
3. 转移覆盖面核对：let（10245）、const（10401）、struct 字段（11457）、tuple 元（11517）、array 元（11534/11542）已调 consume*；call 实参位消费（4084 ArgPlace/4175）核 index 形是否已覆盖，未覆盖则补；return 位、assign 右值位、分支尾值位、match 臂尾值位逐一核对调用链，缺口补 consumeLetPlace 等价调用（分支尾值经 let 绑定时由 let 站点覆盖尾值是 if 表达式的形——需核：let a = if {v[0]} 时 consumeLetPlace 的 value 是 if_expr 而非 index_expr，现行 field 形同理，实施时核对分支尾值消费的既有处理并同法扩展）。
4. match（14144）：checkExpr(mat.val) 后，若任一 case 的绑定载荷类型 owning（literalFieldOwnsHandles）且 scrutinee 为 owned 根位（identifier→consumeBinding；place→commitFieldMove；借用根/borrow 形不消费），在 saved_states 快照前完成消费，使各 case 起点 scrutinee 已消费、合并后保持消费。Copy/通配载荷不消费。let-else/if-let 同形提取核对后同法（记残余若未及）。
5. 循环：field_moves 在循环体的快照/恢复沿现行机制；变量索引 "*" 位保守消费根索引族（fieldPlacesOverlap 已如此）；assign 写回清位已通用。

预期探针变化（A 后）：
- owned 双取/取后读源：t08/t20/u06/u07/u08/u11/u04/e04/e06 → check_rc=1 UseAfterMove（拒绝即预期绿）。
- 借用根：f01/e01 → check 通、运行时第二次空 PASS。
- e05（match 两次）：check 拒绝第二次 match（UseAfterMove）；f06 单次 match PASS。
- e02/e03/e07/e08/f03 单取：check 通（首取消费合法）、运行时 PASS。
- 回归风险：现行语料中「取后仍读源」的合法克隆语义用法将被拒——以 49845/49959/borrow 矩阵与 zig test 同名对比量化，新增拒绝逐条定性（真双取 vs 误伤），误伤回 A 设计修正（如只读借用形 str_eq(v[0]) 等读侧已由 fieldPlaceConsumed 拒绝，与 field 位纪律一致，属预期收紧）。

## 验证顺序

C：build-own.sh 构建→matrix3+matrix4 定向（e/f 组）→绿提交 C。
A：构建→matrix2（u 组）+matrix3/4+t 组定向→绿提交 A。
全量：d/t/u/e/f 五轮 + 49845 的 55 探针 + 49959 c01–c17 + borrow 矩阵 + zig test 基线同名比对（做不完写已跑/未跑清单）。
