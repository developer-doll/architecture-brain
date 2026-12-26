-- Hand-written placeholder data to exercise the query. Day 4 parsers replace it.
INSERT INTO nodes (kind, key, name) VALUES
  ('field',   'field:AddItemRequest.user_id', 'AddItemRequest.user_id'),
  ('api',     'api:CartService.AddItem',      'CartService.AddItem'),
  ('service', 'service:cart',                 'cart'),
  ('service', 'service:frontend',             'frontend')
ON CONFLICT (key) DO NOTHING;

INSERT INTO edges (src, dst, kind, confidence)
SELECT s.id, d.id, v.kind, 0.5
FROM (VALUES
  ('api:CartService.AddItem', 'field:AddItemRequest.user_id', 'HAS_FIELD'),
  ('api:CartService.AddItem', 'service:cart',                 'BELONGS_TO'),
  ('service:frontend',        'api:CartService.AddItem',      'CALLS')
) AS v(src, dst, kind)
JOIN nodes s ON s.key = v.src
JOIN nodes d ON d.key = v.dst
ON CONFLICT (src, dst, kind) DO NOTHING;
