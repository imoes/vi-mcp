-- PREREG_Z19 §5: the count before any outcome is looked at. Reads no outcome (no ok tag, no data.after), only the logged design.
-- Window: the 30 days before the cutoff 2026-12-16T00:00:00Z. Run read-only on the copy: sqlite3 -readonly vi.db < z19_count.sql
WITH a AS (
  SELECT id, conversation,
         json_extract(data, '$.before.offer') AS offer,
         json_extract(data, '$.before.gate.arm') AS gate_arm,
         json_extract(data, '$.before.hold_probability') AS q_hold,
         json_extract(data, '$.before.router') AS router
  FROM object
  WHERE kind = 'experience' AND mode = 'active'
    AND ts >= '2026-11-16T00:00:00Z' AND ts < '2026-12-16T00:00:00Z'
    AND json_extract(data, '$.before.offer') IS NOT NULL
)
SELECT 'eligible_actions' AS what, COUNT(*) AS n FROM a WHERE q_hold IS NOT NULL
UNION ALL SELECT 'eligible_actions_gate_arm', COUNT(*) FROM a WHERE q_hold IS NOT NULL AND gate_arm = 'gate'
UNION ALL SELECT 'eligible_conversations', COUNT(DISTINCT conversation) FROM a WHERE q_hold IS NOT NULL
UNION ALL SELECT 'actions_by_router:' || COALESCE(router, 'none'), COUNT(*) FROM a WHERE q_hold IS NOT NULL GROUP BY router;
