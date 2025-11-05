# Comparison Report

Pre-fix: crash-prone implementation caused worker to exit when oversized upload occurred.

Post-fix: graceful 413 responses, logs indicate handled exception, no worker exit.

(See results JSON in results/ for quantitative metrics.)
