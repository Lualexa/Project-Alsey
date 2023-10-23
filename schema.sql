PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS lobbies (
    id INTEGER PRIMARY KEY NOT NULL,
    server INTEGER NOT NULL,
    game INTEGER NOT NULL,
    start INTEGER NOT NULL DEFAULT (cast(strftime('%s','now') as int))
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY NOT NULL,
    lobby INTEGER NOT NULL,
    player_id INTEGER NOT NULL,
    player_name TEXT NOT NULL,
    player_clan TEXT NOT NULL DEFAULT '',
    message TEXT NOT NULL DEFAULT '',
    timestamp INTEGER NOT NULL DEFAULT (cast(strftime('%s','now') as int)),
    FOREIGN KEY(lobby) REFERENCES lobbies(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS blacklist (
    id INTEGER PRIMARY KEY NOT NULL,
    player_id INTEGER UNIQUE NOT NULL,
    known_name TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    timestamp INTEGER NOT NULL DEFAULT (cast(strftime('%s','now') as int)),
);