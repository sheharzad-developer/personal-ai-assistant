import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { E2E_DATABASE_URL } from '../playwright.config'

const backend = fileURLToPath(new URL('../../backend/', import.meta.url))
const python = `${backend}venv/bin/python`

/** Creates the e2e database if needed, then rebuilds its tables from the migrations. */
export default function globalSetup() {
  const env = { ...process.env, DATABASE_URL: E2E_DATABASE_URL }
  const createDatabase = `
import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
url = make_url(os.environ["DATABASE_URL"])
admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
with admin.connect() as conn:
    if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database}):
        conn.execute(text(f'CREATE DATABASE "{url.database}"'))
`
  execFileSync(python, ['-c', createDatabase], { cwd: backend, env, stdio: 'inherit' })
  execFileSync(python, ['-m', 'alembic', 'downgrade', 'base'], { cwd: backend, env, stdio: 'ignore' })
  execFileSync(python, ['-m', 'alembic', 'upgrade', 'head'], { cwd: backend, env, stdio: 'ignore' })
}
