# Accept residual control variance for the corrected kernel

Status: accepted, 2026-12-03; scoped to the corrected kernel under #114.

The maintainer accepts the residual control variance observed in the issue #130
protocol-v2 diagnosis because stronger process isolation cannot guarantee stable
CPU-frequency behavior on this host, and grants a **kernel investment GO with
variance accepted** to proceed under #114. This explicitly waives the kernel's
control-stability requirement under #114; it does not reclassify #112's historical
inconclusive outcome or claim the measured control-stability gate passed. The
waiver changes no numerical gain/regression threshold, compatibility, route,
CPU/wall, memory, provenance or installed-artifact requirement. The 14-pass kernel
remains disabled until the remaining #114 requirements are met; this decision does
not complete #97 or authorize release outside the bounded #114 slice.
