#!/usr/bin/env bash
set -euo pipefail
psql "${DATABASE_URL:?DATABASE_URL required}" -f supabase/tests/schema_test.sql
