#!/bin/bash
until grep -q DONE /private/tmp/claude-501/-Users-hopegiver-workspace/e4669b94-e3d5-43d3-9839-3437b86219c8/scratchpad/qa1/t8/a2-summary.txt 2>/dev/null; do sleep 5; done
/private/tmp/claude-501/-Users-hopegiver-workspace/e4669b94-e3d5-43d3-9839-3437b86219c8/scratchpad/qa1/t8/run.sh a4 mA4 base route/internal/engine/rules.go route/internal/engine/decode.go route/internal/engine/typecheck.go route/internal/engine/openapi.go
