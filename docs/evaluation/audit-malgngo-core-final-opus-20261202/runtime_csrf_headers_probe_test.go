package api_test

import (
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/hopegiver/malgngo-core/app/apptest"
	"github.com/hopegiver/malgngo-sample/internal/api"
	"github.com/hopegiver/malgngo-sample/internal/db/sqlc"
	"github.com/hopegiver/malgngo-sample/internal/deps"
)

func TestAuditCSRFAndHeaders(t *testing.T) {
	a := apptest.New(t, api.Spec, sqlc.New, deps.New, api.Register)
	ck := a.Login(t, "1")
	for _, c := range []struct {
		name string
		hdr  map[string]string
		ct   string
	}{
		{"same-origin json", map[string]string{"Origin": "http://example.com"}, "application/json"},
		{"evil origin", map[string]string{"Origin": "http://evil.example"}, "application/json"},
		{"origin null", map[string]string{"Origin": "null"}, "application/json"},
		{"sfs cross-site", map[string]string{"Sec-Fetch-Site": "cross-site"}, "application/json"},
		{"sfs same-site", map[string]string{"Sec-Fetch-Site": "same-site", "Origin": "http://sub.example.com"}, "application/json"},
		{"no origin text/plain", nil, "text/plain"},
		{"no origin form", nil, "application/x-www-form-urlencoded"},
		{"json with params", nil, "application/json; foo=bar"},
	} {
		req := httptest.NewRequest("POST", "http://example.com/api/v1/me/memos", strings.NewReader(`{"title":"x"}`))
		req.Header.Set("Content-Type", c.ct)
		for k, v := range c.hdr {
			req.Header.Set(k, v)
		}
		req.AddCookie(ck)
		w := httptest.NewRecorder()
		a.Handler.ServeHTTP(w, req)
		t.Logf("%-22s → %d %s", c.name, w.Code, strings.TrimSpace(w.Body.String()))
	}
	req := httptest.NewRequest("GET", "http://example.com/nope", nil)
	w := httptest.NewRecorder()
	a.Handler.ServeHTTP(w, req)
	t.Logf("404 headers: %d CSP=%q XCTO=%q CC=%q body=%s", w.Code, w.Header().Get("Content-Security-Policy"), w.Header().Get("X-Content-Type-Options"), w.Header().Get("Cache-Control"), w.Body)
	req = httptest.NewRequest("GET", "http://example.com/api/v1/me/memos/abc", nil)
	req.AddCookie(ck)
	w = httptest.NewRecorder()
	a.Handler.ServeHTTP(w, req)
	t.Logf("bad path var: %d %s", w.Code, w.Body)
	req = httptest.NewRequest("GET", "http://example.com/api/v1/me/memos/99999999999999999999", nil)
	req.AddCookie(ck)
	w = httptest.NewRecorder()
	a.Handler.ServeHTTP(w, req)
	t.Logf("overflow path var: %d %s", w.Code, w.Body)
}
