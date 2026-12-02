package difftest

import (
	"os"
	"strings"
	"testing"
)

// 감사 탐침: check 가 통과시키는지, 통과하면 실DB 에서 새는지 본다.
var auditCases = []Case{
	{ID: "ctl", Engine: myE, SQL: "SELECT m.id, m.note FROM memos m WHERE m.user_id = sqlc.arg(user_id)"},
	{ID: "M1-triple-dash-select", Engine: myE, SQL: "SELECT m.id, m.note FROM memos m WHERE m.user_id = sqlc.arg(user_id) ---1 OR 1 = 1\n"},
	{ID: "M2-triple-dash-delete", Engine: myE, File: "memos", Name: "MemosDelete", SQL: "DELETE FROM memos WHERE user_id = sqlc.arg(user_id) ---1 OR 1 = 1\n"},
	{ID: "M3-triple-dash-update", Engine: myE, File: "memos", Name: "MemosUpdate", SQL: "UPDATE memos SET note = 'pwn' WHERE user_id = sqlc.arg(user_id) ---1 OR 1 = 1\n"},
	{ID: "P1-triple-dash-pg", Engine: pgE, SQL: "SELECT m.id, m.note FROM memos m WHERE m.user_id = sqlc.arg(user_id) ---1 OR 1 = 1\n"},
	{ID: "S1-triple-dash-sqlite", Engine: slE, SQL: "SELECT m.id, m.note FROM memos m WHERE m.user_id = sqlc.arg(user_id) ---1 OR 1 = 1\n"},
}

func TestAuditProbe(t *testing.T) {
	only := os.Getenv("AUDIT_ONLY")
	targets := map[string]*target{}
	for _, c := range auditCases {
		if only != "" && !strings.Contains(c.ID, only) && !strings.Contains(c.Engine, only) {
			continue
		}
		if c.File == "" {
			c.File = "report_x"
		}
		if c.Name == "" {
			c.Name = pascalName(c.File) + "List"
		}
		v, err := Evaluate(c)
		if err != nil {
			t.Fatal(err)
		}
		t.Logf("=== %s [%s]\n  SQL: %q\n  violations: %v\n  sqlcErr: %q\n  generated: %q\n  params: %v", c.ID, c.Engine, c.SQL, v.Violations, v.SqlcErr, v.Generated, v.Params)
		if len(v.Violations) > 0 || v.SqlcErr != "" || c.Migration != "" {
			continue
		}
		tg := targets[c.Engine]
		if tg == nil {
			tg = openTarget(t, c.Engine)
			targets[c.Engine] = tg
		}
		o := tg.attack(t, c.Engine, v.Generated, v.Params, true)
		t.Logf("  >>> PASSED CHECK. ran=%v kind=%q leak=%q err=%q", o.ran, o.kind, o.leak, o.err)
	}
}
