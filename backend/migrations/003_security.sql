-- Supabase exposes public tables through its Data API. RLS with no policies
-- blocks the anon/authenticated roles; the backend connects as the table owner.
ALTER TABLE nodes             ENABLE ROW LEVEL SECURITY;
ALTER TABLE edges             ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks            ENABLE ROW LEVEL SECURITY;
ALTER TABLE evidence          ENABLE ROW LEVEL SECURITY;
ALTER TABLE schema_migrations ENABLE ROW LEVEL SECURITY;
ALTER VIEW impact_edges SET (security_invoker = true);
