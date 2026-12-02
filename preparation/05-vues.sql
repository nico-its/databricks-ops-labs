CREATE OR REPLACE VIEW formation.commun.mon_audit AS
SELECT event_time, action_name, request_params, user_identity.email AS email
FROM system.access.audit
WHERE user_identity.email = current_user();
CREATE OR REPLACE VIEW formation.commun.mes_requetes AS
SELECT start_time, statement_text, statement_type, compute.warehouse_id AS warehouse_id
FROM system.query.history
WHERE executed_by = current_user()
