package checks

import "testing"

func TestAuditFKToOthersParent(t *testing.T) {
	mig := `CREATE TABLE projects (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id bigint NOT NULL, name text NOT NULL);
CREATE TABLE tasks (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, user_id bigint NOT NULL, project_id bigint NOT NULL, title text NOT NULL, CONSTRAINT tasks_project_fk FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE RESTRICT);`
	sc, vs := ParseMigrationsFor(EnginePG, map[string]string{"0001_a.up.sql": mig})
	vs = append(vs, MigrationDDL(EnginePG, map[string]string{"0001_a.up.sql": mig})...)
	own, v2 := ParseOwnership("projects: user_id\ntasks: user_id\n")
	vs = append(vs, v2...)
	vs = append(vs, OwnershipComplete(sc.Tables, own, sc)...)
	q := "-- name: TasksInsert :one\nINSERT INTO tasks (user_id, project_id, title) VALUES (sqlc.arg(user_id), sqlc.arg(project_id), sqlc.arg(title)) RETURNING id;\n" +
		"-- name: TasksMove :execrows\nUPDATE tasks SET project_id = sqlc.arg(project_id) WHERE id = sqlc.arg(id) AND user_id = sqlc.arg(user_id);\n"
	vs = append(vs, QueryFile("tasks", q, sc)...)
	gen := map[string]string{"tasks.sql.go": "package sqlc\nimport \"context\"\ntype TasksInsertParams struct{ UserID, ProjectID int64; Title string }\ntype TasksMoveParams struct{ ProjectID, ID, UserID int64 }\nfunc (q *Queries) TasksInsert(ctx context.Context, arg TasksInsertParams) (int64, error) { return 0, nil }\nfunc (q *Queries) TasksMove(ctx context.Context, arg TasksMoveParams) (int64, error) { return 0, nil }\n"}
	vs = append(vs, GeneratedOwnership("tasks", own, q, gen, sc)...)
	t.Logf("violations=%d\n%s", len(Errors(vs)), Format(Errors(vs)))
}
