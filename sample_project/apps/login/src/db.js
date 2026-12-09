import pg from 'pg'
import { readSecret } from './secrets.js'

const passwordRetryMs = 30000

let pool

// The password is rendered by the vault-agent once db_password is set in the vault.
async function waitForPassword () {
  for (;;) {
    const password = readSecret('db_password', 'PGPASSWORD')
    if (password) {
      return password
    }
    console.error(`DB password is not available, retrying in ${passwordRetryMs / 1000}s.`)
    await new Promise((resolve) => setTimeout(resolve, passwordRetryMs))
  }
}

export async function getPool () {
  if (pool) {
    return pool
  }
  const password = await waitForPassword()
  if (pool) {
    return pool
  }
  pool = new pg.Pool({
    host: process.env.PGHOST || 'db',
    port: Number(process.env.PGPORT || 5432),
    user: process.env.PGUSER || 'postgres',
    database: process.env.PGDATABASE || 'postgres',
    password,
    max: 5
  })
  return pool
}
