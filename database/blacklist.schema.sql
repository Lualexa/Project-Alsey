PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS blacklist (
    player_id INTEGER PRIMARY KEY UNIQUE NOT NULL,
    name TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    timestamp INTEGER NOT NULL DEFAULT (cast(strftime('%s','now') as int))
);