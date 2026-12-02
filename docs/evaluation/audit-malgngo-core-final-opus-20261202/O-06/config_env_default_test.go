package config

import "testing"

func TestAuditEnvDefault(t *testing.T) {
	base := map[string]string{"APP_DATABASE_URL": "postgres://app:changeme@db/app", "APP_TRUSTED_PROXIES": "0.0.0.0/0", "APP_COOKIE_SECURE": "false"}
	l := FromMap(base)
	s := LoadServer(l)
	t.Logf("APP_ENV 없음: Env=%q err=%v", s.Env, l.Err())
	base["APP_ENV"] = "prod"
	l = FromMap(base)
	s = LoadServer(l)
	t.Logf("APP_ENV=prod: err=%v", l.Err())
	base["APP_ENV"] = "PROD"
	l = FromMap(base)
	LoadServer(l)
	t.Logf("APP_ENV=PROD: err=%v", l.Err())
}
