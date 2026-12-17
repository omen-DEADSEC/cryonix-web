"""AC-10: audit entries cannot be edited or deleted, enforced by PostgreSQL itself.

Allowed: clearing actor_id when a user is removed (ON DELETE SET NULL; name and role were
copied), and deleting rows marked is_sample (the sample rows of migration 0002).
"""

from django.db import migrations

CREATE = """
CREATE OR REPLACE FUNCTION audit_entry_unchangeable() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.is_sample THEN
            RETURN OLD;
        END IF;
        RAISE EXCEPTION 'Audit entries cannot be deleted';
    END IF;
    IF (NEW.id, NEW.created_at, NEW.actor_name, NEW.actor_role, NEW.category, NEW.action,
        NEW.target, NEW.details, NEW.is_sample)
       IS DISTINCT FROM
       (OLD.id, OLD.created_at, OLD.actor_name, OLD.actor_role, OLD.category, OLD.action,
        OLD.target, OLD.details, OLD.is_sample)
       OR (NEW.actor_id IS NOT NULL AND NEW.actor_id IS DISTINCT FROM OLD.actor_id) THEN
        RAISE EXCEPTION 'Audit entries cannot be changed';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_entry_unchangeable
    BEFORE UPDATE OR DELETE ON audit_auditentry
    FOR EACH ROW EXECUTE FUNCTION audit_entry_unchangeable();
"""

DROP = """
DROP TRIGGER IF EXISTS audit_entry_unchangeable ON audit_auditentry;
DROP FUNCTION IF EXISTS audit_entry_unchangeable();
"""


class Migration(migrations.Migration):
    dependencies = [("audit", "0002_sample_entries")]

    operations = [migrations.RunSQL(CREATE, DROP)]
