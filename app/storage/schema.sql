CREATE TABLE IF NOT EXISTS submissions (
    id          text PRIMARY KEY,
    case_id     text NOT NULL,
    status      text NOT NULL DEFAULT 'new',
    error       text NOT NULL DEFAULT '',
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS model_calls (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    at             timestamptz NOT NULL DEFAULT now(),
    agent          text NOT NULL,
    model          text NOT NULL,
    input_tokens   int NOT NULL,
    output_tokens  int NOT NULL
);

-- The record. Lines are added and never changed.
CREATE TABLE IF NOT EXISTS record (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id       text NOT NULL UNIQUE,   -- stops a repeated step from adding its line twice
    submission_id  text NOT NULL REFERENCES submissions(id),
    at             timestamptz NOT NULL DEFAULT now(),
    actor          text NOT NULL,
    role           text NOT NULL,
    action         text NOT NULL,
    data           jsonb NOT NULL
);

-- Two locks on the record. The app's own database user loses the right to change or delete lines,
-- and a trigger refuses it for everyone, including a database administrator.
REVOKE UPDATE, DELETE, TRUNCATE ON record FROM CURRENT_USER;

CREATE OR REPLACE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'The record can only be added to';
END $$;

CREATE OR REPLACE TRIGGER record_is_permanent
    BEFORE UPDATE OR DELETE OR TRUNCATE ON record
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();
