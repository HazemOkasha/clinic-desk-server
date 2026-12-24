# Clinic Desk server

Runs Clinic Desk for several devices and several clinics. Needs Node 20 or newer, PostgreSQL 16 (with `pg_trgm`), and HTTPS in front.

## Set up
1. Put this folder on the server and run `npm ci`.
2. Create an empty PostgreSQL database and an owner account. Copy `.env.example` to `.env` and fill it in.
3. Load the settings: `set -a; . ./.env; set +a`
4. `node cli.js migrate` prepares the database.
5. New clinic: `node cli.js create "Clinic name" username "Full name"`. It prints a temporary password once.
   Existing data: in Clinic Desk open Settings, Download full backup, then `node cli.js import backup.json "Clinic name"`. Everyone gets a new temporary password.
6. `node app.js` starts it. `clinic-desk.service.example` keeps it running; `Caddyfile.example` adds HTTPS.

Sign-in works only over HTTPS. For a trial on one computer set `COOKIE_SECURE=0` and open http://localhost:8080.

## Every day
- Back up at night: `node cli.js backup /var/backups/clinic-desk` (records and files). Copy it to another place.
- Test a restore every month: `node cli.js restore FILE.dump postgres://…/clinic_test` into a separate, empty database.
- `GET /healthz` answers `{"ok":1}` when the server and database work.

## Parts
| File | What it does |
|---|---|
| `app.js` | requests, sessions, files, live updates |
| `rules.js` | who may read and change what |
| `core.js` | the save engine, shared with the page |
| `db.js`, `schema.sql` | PostgreSQL tables, limits, separation of clinics |
| `cli.js` | setup, import, backup, restore |
| `public/index.html` | the Clinic Desk page |

## Not tested yet
The Caddy and service examples, a public server with real HTTPS, and Safari. Test them on a trial server first.
