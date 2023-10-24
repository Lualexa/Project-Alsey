PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS blacklist (
    id INTEGER PRIMARY KEY NOT NULL,
    player_id INTEGER UNIQUE NOT NULL,
    name TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    timestamp INTEGER NOT NULL DEFAULT (cast(strftime('%s','now') as int))
);