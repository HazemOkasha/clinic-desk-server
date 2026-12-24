-- Clinic Desk database. Run by the owner role; the application connects as clinic_app, which can only reach one clinic at a time.
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE TABLE IF NOT EXISTS schema_version(v int PRIMARY KEY, at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS clinics(id uuid PRIMARY KEY DEFAULT gen_random_uuid(), name text NOT NULL, rev bigint NOT NULL DEFAULT 0, base bigint NOT NULL DEFAULT 0, lo bigint NOT NULL DEFAULT 0, hi bigint NOT NULL DEFAULT 0, created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS users(clinic_id uuid NOT NULL REFERENCES clinics(id), id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL DEFAULT 0, deleted boolean NOT NULL DEFAULT false, username text NOT NULL, is_admin boolean NOT NULL DEFAULT false, disabled boolean NOT NULL DEFAULT false, pw_hash text, recovery_hash text, fails int NOT NULL DEFAULT 0, locked_until timestamptz, data jsonb NOT NULL, PRIMARY KEY(clinic_id,id));
CREATE UNIQUE INDEX IF NOT EXISTS users_name ON users(lower(username)) WHERE NOT deleted;
CREATE TABLE IF NOT EXISTS sessions(token_hash bytea PRIMARY KEY, clinic_id uuid NOT NULL, user_id text NOT NULL, csrf text NOT NULL, keep boolean NOT NULL, created timestamptz NOT NULL DEFAULT now(), seen timestamptz NOT NULL DEFAULT now(), ip text, agent text, FOREIGN KEY(clinic_id,user_id) REFERENCES users(clinic_id,id) ON DELETE CASCADE);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions(clinic_id,user_id);
CREATE TABLE IF NOT EXISTS patients(clinic_id uuid NOT NULL REFERENCES clinics(id), id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, name text NOT NULL, phone text NOT NULL DEFAULT '', balance numeric(14,2) NOT NULL DEFAULT 0 CHECK(balance>=0), wallet numeric(14,2) NOT NULL DEFAULT 0 CHECK(wallet>=0), data jsonb NOT NULL, PRIMARY KEY(clinic_id,id));
CREATE INDEX IF NOT EXISTS patients_search ON patients USING gin((lower(name||' '||phone)) gin_trgm_ops);
CREATE TABLE IF NOT EXISTS appointments(clinic_id uuid NOT NULL, id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, patient_id text NOT NULL, doctor text NOT NULL DEFAULT '', day date NOT NULL, status text NOT NULL CHECK(status IN('Confirmed','Arrived','In Treatment','Checkout','Completed','Cancelled','Follow-up needed')), data jsonb NOT NULL, PRIMARY KEY(clinic_id,id), FOREIGN KEY(clinic_id,patient_id) REFERENCES patients(clinic_id,id));
CREATE INDEX IF NOT EXISTS appointments_day ON appointments(clinic_id,day) WHERE NOT deleted;
CREATE INDEX IF NOT EXISTS appointments_patient ON appointments(clinic_id,patient_id);
CREATE INDEX IF NOT EXISTS appointments_doctor ON appointments(clinic_id,doctor);
CREATE TABLE IF NOT EXISTS invoices(clinic_id uuid NOT NULL, id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, patient_id text NOT NULL, number text NOT NULL, doctor text NOT NULL DEFAULT '', day date NOT NULL, total numeric(14,2) NOT NULL CHECK(total>=0), paid numeric(14,2) NOT NULL CHECK(paid>=0 AND paid<=total+0.01), appointment_id text, data jsonb NOT NULL, PRIMARY KEY(clinic_id,id), FOREIGN KEY(clinic_id,patient_id) REFERENCES patients(clinic_id,id));
CREATE UNIQUE INDEX IF NOT EXISTS invoices_number ON invoices(clinic_id,number) WHERE NOT deleted;
CREATE UNIQUE INDEX IF NOT EXISTS invoices_visit ON invoices(clinic_id,appointment_id) WHERE appointment_id IS NOT NULL AND NOT deleted;
CREATE INDEX IF NOT EXISTS invoices_patient ON invoices(clinic_id,patient_id);
CREATE INDEX IF NOT EXISTS invoices_doctor ON invoices(clinic_id,doctor);
CREATE TABLE IF NOT EXISTS payments(clinic_id uuid NOT NULL, id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, patient_id text NOT NULL, amount numeric(14,2) NOT NULL, method text NOT NULL DEFAULT '', day date NOT NULL, doctor text NOT NULL DEFAULT '', data jsonb NOT NULL, PRIMARY KEY(clinic_id,id), FOREIGN KEY(clinic_id,patient_id) REFERENCES patients(clinic_id,id));
CREATE INDEX IF NOT EXISTS payments_day ON payments(clinic_id,day);
CREATE TABLE IF NOT EXISTS prescriptions(clinic_id uuid NOT NULL, id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, patient_id text NOT NULL, doctor text NOT NULL DEFAULT '', data jsonb NOT NULL, PRIMARY KEY(clinic_id,id), FOREIGN KEY(clinic_id,patient_id) REFERENCES patients(clinic_id,id));
CREATE TABLE IF NOT EXISTS lab_cases(clinic_id uuid NOT NULL, id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, patient_id text NOT NULL, doctor text NOT NULL DEFAULT '', cost numeric(14,2) NOT NULL DEFAULT 0 CHECK(cost>=0), data jsonb NOT NULL, PRIMARY KEY(clinic_id,id), FOREIGN KEY(clinic_id,patient_id) REFERENCES patients(clinic_id,id));
CREATE TABLE IF NOT EXISTS expenses(clinic_id uuid NOT NULL REFERENCES clinics(id), id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, amount numeric(14,2) NOT NULL DEFAULT 0, day date NOT NULL, data jsonb NOT NULL, PRIMARY KEY(clinic_id,id));
CREATE TABLE IF NOT EXISTS inventory(clinic_id uuid NOT NULL REFERENCES clinics(id), id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, name text NOT NULL, quantity numeric(14,2) NOT NULL CHECK(quantity>=0), data jsonb NOT NULL, PRIMARY KEY(clinic_id,id));
CREATE UNIQUE INDEX IF NOT EXISTS inventory_name ON inventory(clinic_id,lower(name)) WHERE NOT deleted;
-- lists with no money or patient key of their own: stock history, messages, doctors, staff, settings, replaced values
CREATE TABLE IF NOT EXISTS records(clinic_id uuid NOT NULL REFERENCES clinics(id), c text NOT NULL CHECK(c IN('log','msgs','docs','staff','conf','kv')), id text NOT NULL, rev bigint NOT NULL, ord bigint NOT NULL, deleted boolean NOT NULL DEFAULT false, data jsonb NOT NULL, PRIMARY KEY(clinic_id,c,id));
CREATE TABLE IF NOT EXISTS files(clinic_id uuid NOT NULL, id text NOT NULL, patient_id text NOT NULL, name text NOT NULL, kind text NOT NULL, type text NOT NULL, size bigint NOT NULL, sha256 text NOT NULL, stored text NOT NULL, state text NOT NULL DEFAULT 'pending' CHECK(state IN('pending','live','deleted')), by_user text, created timestamptz NOT NULL DEFAULT now(), deleted_at timestamptz, PRIMARY KEY(clinic_id,id), FOREIGN KEY(clinic_id,patient_id) REFERENCES patients(clinic_id,id));
CREATE INDEX IF NOT EXISTS files_patient ON files(clinic_id,patient_id);
CREATE TABLE IF NOT EXISTS saves(clinic_id uuid NOT NULL, tx text NOT NULL, user_id text NOT NULL, res jsonb NOT NULL, at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(clinic_id,tx));
CREATE INDEX IF NOT EXISTS saves_at ON saves(at);
CREATE TABLE IF NOT EXISTS audit_log(id bigserial PRIMARY KEY, clinic_id uuid, user_id text, username text, ip text, at timestamptz NOT NULL DEFAULT now(), action text NOT NULL, entity text, entity_id text, detail jsonb);
CREATE INDEX IF NOT EXISTS audit_clinic ON audit_log(clinic_id,at);
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['users','patients','appointments','invoices','payments','prescriptions','lab_cases','expenses','inventory','records'] LOOP EXECUTE format('CREATE INDEX IF NOT EXISTS %I ON %I(clinic_id,rev)',t||'_rev',t); END LOOP;
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='clinic_app') THEN CREATE ROLE clinic_app LOGIN; END IF;
 FOREACH t IN ARRAY ARRAY['clinics','users','sessions','patients','appointments','invoices','payments','prescriptions','lab_cases','expenses','inventory','records','files','saves','audit_log'] LOOP
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY',t); EXECUTE format('DROP POLICY IF EXISTS one_clinic ON %I',t);
  EXECUTE format('CREATE POLICY one_clinic ON %I TO clinic_app USING(%I=nullif(current_setting(''app.clinic'',true),'''')::uuid) WITH CHECK(%I=nullif(current_setting(''app.clinic'',true),'''')::uuid)',t,CASE WHEN t='clinics' THEN 'id' ELSE 'clinic_id' END,CASE WHEN t='clinics' THEN 'id' ELSE 'clinic_id' END);
 END LOOP; END $$;
GRANT USAGE ON SCHEMA public TO clinic_app;
GRANT SELECT,INSERT,UPDATE ON users,patients,appointments,invoices,payments,prescriptions,lab_cases,expenses,inventory,records,files,saves TO clinic_app;
GRANT SELECT,UPDATE(rev,lo,hi) ON clinics TO clinic_app;
GRANT SELECT,INSERT,UPDATE,DELETE ON sessions TO clinic_app;
GRANT INSERT ON audit_log TO clinic_app; GRANT USAGE ON SEQUENCE audit_log_id_seq TO clinic_app;
-- the only two lookups that happen before the clinic is known
CREATE OR REPLACE FUNCTION find_login(u text) RETURNS TABLE(clinic_id uuid,id text) LANGUAGE sql SECURITY DEFINER SET search_path=public AS $$ SELECT clinic_id,id FROM users WHERE lower(username)=lower(u) AND NOT deleted $$;
CREATE OR REPLACE FUNCTION find_session(h bytea) RETURNS TABLE(clinic_id uuid,user_id text,csrf text,keep boolean,created timestamptz,seen timestamptz) LANGUAGE sql SECURITY DEFINER SET search_path=public AS $$ SELECT clinic_id,user_id,csrf,keep,created,seen FROM sessions WHERE token_hash=h $$;
CREATE OR REPLACE FUNCTION username_taken(u text) RETURNS boolean LANGUAGE sql SECURITY DEFINER SET search_path=public AS $$ SELECT EXISTS(SELECT 1 FROM users WHERE lower(username)=lower(u) AND NOT deleted) $$;
REVOKE ALL ON FUNCTION find_login(text),find_session(bytea),username_taken(text) FROM PUBLIC; GRANT EXECUTE ON FUNCTION find_login(text),find_session(bytea),username_taken(text) TO clinic_app;
INSERT INTO schema_version(v) VALUES(1) ON CONFLICT DO NOTHING;
