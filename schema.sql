PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS lobbies (
    id INTEGER PRIMARY KEY NOT NULL,
    server INTEGER NOT NULL,
    game INTEGER NOT NULL,
    start INTEGER NOT NULL DEFAULT (cast(strftime('%s','now') as int))
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY NOT NULL,
    player_id INTEGER NOT NULL,
    player_name TEXT NOT NULL,
    player_clan TEXT NOT NULL DEFAULT '',
    lobby INTEGER NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    FOREIGN KEY(lobby) REFERENCES lobbies(id) ON DELETE RESTRICT
);


INSERT OR IGNORE INTO lobbies (id,server,game) VALUES (0, 0, 0);