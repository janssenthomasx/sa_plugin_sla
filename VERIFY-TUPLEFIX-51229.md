# VERIFY tuplefix-51229 (muse 51229)

Date: 2026-12-13 CST. Machine: 25027 (0bjhddea-RWzdJRUy7S, FRP VPS3).
Base: sa_plugin_sla master 44ffe32b, branch fix-tuplefix-51229.
Fix sla: 159219938B sha256 1a170f35402857bd (prefix as logged).

## Root cause and fix

sret result registers hold a pointer to a caller-frame stack slot.
`sret_result_regs` guarded only same-function release; heap-variant
`return <sret binding>`, tail return, and owned call arguments could
hand the dangling stack pointer to a receiver that frees it as a heap
shell (free(): invalid size rc=134, gdb-proven on psa minim3 q4).
Layering: /media/vdb/xiaomao/tuplefix-51229/LAYERING-51229.md
sha256 857e3d059a0992558a1f522c75e78cea74196f11cd1769e134171a84235bf5c8.

Fix (src/codegen.zig +45/-2): `materializeSretEscape(reg, ty)` allocs a
heap shell of sretSlotSize, copies scalars via emitCopySretScalarsInto,
retires the slot register; applied at return-stmt heap branch,
tail-return heap branch, and owned (non-borrow) call-arg lowering.

Bisect caliber: first-bad c23127b9 (tuplefix-106) per muse ruling
"SKIP counts as BAD" (sa UseAfterMove trap1009), last-good 0e84aeff;
bisect4-result.txt sha256 c440a7c2... (prefix as logged).

## Verification (all on 25027, fix sla above)

- Probes p1-p8: 8/8 PASS (run rc=0, err empty); pre-fix p7_nested and
  p8_subzero were rc=134. logs/probes-after.log sha256
  34e7cd95f0b1637f26ac11544b1e9381c65667e1fdf45b5083cb1b5d9368e94f.
- minim3 q0-q6: all sla/sa/run rc=0. logs/minim3-fix.log sha256
  64ebb659e661c418ec7b0c6a3f89257bd4b0e5ede94175ec94d0fca3bc927ed1.
- Matrix59 shards: 43 PASS / 15 REJECT-UseAfterMove / 1 SYNTAX
  (d18 known invalid probe), SIGNAL zero; same profile as the A2
  landing matrix. logs/matrix-tuplefix-tfshard{0,1,2}.log.
- Match 30: 27 PASS + p06 REJECT-UseAfterMove (design flip) +
  p05/p07 OTHER (baseline-same probe errors). Const c01-c17: all as
  expected. Borrow: 14/14. t110: 4/4 as expected.
  logs/regress-tuplefix.log sha256
  3fd03b16d553c085da463dd79454708203fb0f37abf433dd44935f49f2def8a3,
  ALL DONE 2026-12-13_09:44:14.
- zig test: first run hung (test pid 1690947 pipe_read, 35s CPU in
  28:58; evidence logs/zigtest-hang-evidence-0944.log sha256
  fe683a3114dbf21782d7ff68b4dd203d25c8ee21ce3231bda65800c77cec595e,
  terminated rc=143). Rerun 09:44:35-09:48:25: 446/449 passed,
  3 failed, same names as baseline (sla sab backend lowers typed vec
  index directly; shared result generic inner types; sla test
  single-field struct element field store), no new failure names.
  logs/zigtest-tuplefix-rerun.log sha256
  1493fdcd8df9ff627f8dc220eb12ddcf24bf0f2ca1548d364bada876fd0f350a.

## Retained

- Not pushed, master untouched: fix + this doc are local commits on
  fix-tuplefix-51229, awaiting muse verification before landing.
- SAB mirror not done (same retained item as C/A stages).
- psa-side UnsignedZeroComparison (len usize) is a separate open
  ruling item, not touched here.
