-- SQLite 3. Store monetary amounts in fen. ISO timestamps with fixed +08:00.
-- entity_key must include tenant, PIN alias, report, attribution and all dimensions.
PRAGMA foreign_keys=ON;
CREATE TABLE snapshot(
 shop TEXT NOT NULL, source TEXT NOT NULL, entity_key TEXT NOT NULL,
 event_at TEXT NOT NULL, available_at TEXT NOT NULL, payload_json TEXT NOT NULL,
 PRIMARY KEY(shop,source,entity_key,event_at,available_at));
CREATE TABLE keyword_version(
 shop TEXT NOT NULL, pin_ref TEXT NOT NULL, campaign TEXT NOT NULL, grp TEXT NOT NULL,
 kw TEXT NOT NULL, name TEXT NOT NULL, match_type INTEGER NOT NULL, sku TEXT,
 valid_from TEXT NOT NULL, valid_to TEXT, pc_fen INTEGER NOT NULL, wl_fen INTEGER NOT NULL,
 config_hash TEXT NOT NULL, PRIMARY KEY(shop,pin_ref,campaign,grp,kw,valid_from));
CREATE TABLE shop_day(
 shop TEXT NOT NULL, day TEXT NOT NULL, asof TEXT NOT NULL, spend_fen INTEGER,
 paid_fen INTEGER, refund_fen INTEGER, uv INTEGER, organic_uv INTEGER,
 complete INTEGER NOT NULL, scope_version TEXT NOT NULL, PRIMARY KEY(shop,day,asof));
CREATE TABLE model_release(
 version TEXT PRIMARY KEY, trained_until TEXT NOT NULL, artifact_hash TEXT NOT NULL,
 metrics_json TEXT NOT NULL, approved_by TEXT, released_at TEXT);
CREATE TABLE decision(
 id TEXT PRIMARY KEY, shop TEXT NOT NULL, pin_ref TEXT NOT NULL, campaign TEXT NOT NULL,
 grp TEXT NOT NULL, kw TEXT NOT NULL, device INTEGER NOT NULL CHECK(device in(1,2)),
 slot TEXT NOT NULL, asof TEXT NOT NULL, version TEXT NOT NULL REFERENCES model_release(version),
 features_json TEXT NOT NULL, reason TEXT NOT NULL, action TEXT NOT NULL,
 old_pair TEXT NOT NULL, target_pair TEXT, reserve_fen INTEGER NOT NULL DEFAULT 0,
 expires_at TEXT NOT NULL, UNIQUE(shop,pin_ref,campaign,grp,kw,slot));
CREATE TABLE action_event(
 id INTEGER PRIMARY KEY, decision_id TEXT NOT NULL REFERENCES decision(id),
 ts TEXT NOT NULL, actor TEXT NOT NULL, status TEXT NOT NULL,
 trace_id TEXT, readback_pair TEXT, detail TEXT);
CREATE UNIQUE INDEX one_send ON action_event(decision_id) WHERE status='SENT';
CREATE TABLE experiment(
 cluster_id TEXT NOT NULL, window_start TEXT NOT NULL, arm TEXT NOT NULL,
 propensity REAL NOT NULL CHECK(propensity>0 AND propensity<=1),
 window_end TEXT NOT NULL, policy TEXT NOT NULL, PRIMARY KEY(cluster_id,window_start));
CREATE TABLE outcome(
 cluster_id TEXT NOT NULL, window_start TEXT NOT NULL, asof TEXT NOT NULL,
 mature INTEGER NOT NULL, values_json TEXT NOT NULL,
 PRIMARY KEY(cluster_id,window_start,asof),
 FOREIGN KEY(cluster_id,window_start) REFERENCES experiment(cluster_id,window_start));
