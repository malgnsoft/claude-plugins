package checks

import (
	"testing"
)

func auditMig(t *testing.T, engine, mig string) []Violation {
	sc, vs := ParseMigrationsFor(engine, map[string]string{"0001_a.up.sql": mig})
	vs = append(vs, MigrationDDL(engine, map[string]string{"0001_a.up.sql": mig})...)
	own, v2 := ParseOwnership("memos: user_id\n")
	vs = append(vs, v2...)
	vs = append(vs, OwnershipComplete(sc.Tables, own, sc)...)
	return vs
}

func TestAuditProbeMigrations(t *testing.T) {
	for _, c := range []struct{ engine, mig string }{
		{EngineSQLite, "CREATE TABLE memos (id integer PRIMARY KEY AUTOINCREMENT, user_id text NOT NULL COLLATE NOCASE, note text NOT NULL);"},
		{EngineSQLite, "CREATE TABLE memos (id integer PRIMARY KEY AUTOINCREMENT, user_id text NOT NULL, note text NOT NULL);\nCREATE UNIQUE INDEX memos_u ON memos (user_id COLLATE NOCASE, note);"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id integer NOT NULL, note text NOT NULL);"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id smallint NOT NULL, note text NOT NULL);"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id text COLLATE ucs_basic NOT NULL, note text NOT NULL);"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id bigint NOT NULL, note text NOT NULL);\nALTER TABLE memos RENAME COLUMN user_id TO owner_old;\nALTER TABLE memos RENAME COLUMN note TO user_id;"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id bigint NOT NULL, note text NOT NULL);\nALTER TABLE memos ALTER COLUMN user_id TYPE integer;"},
		{EngineMySQL, "CREATE TABLE memos (id bigint NOT NULL AUTO_INCREMENT PRIMARY KEY, user_id int NOT NULL, note text NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id numeric(5,0) NOT NULL, note text NOT NULL);"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id real NOT NULL, note text NOT NULL);"},
		{EnginePG, "CREATE TABLE memos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id double precision NOT NULL, note text NOT NULL);"},
		{EngineSQLite, "CREATE TABLE memos (id integer PRIMARY KEY AUTOINCREMENT, user_id real NOT NULL, note text NOT NULL);"},
	} {
		vs := auditMig(t, c.engine, c.mig)
		t.Logf("%s | %q\n  => %d violations: %s", c.engine, c.mig, len(Errors(vs)), Format(Errors(vs)))
	}
}
