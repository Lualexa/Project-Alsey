PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS lobbies (
    id INTEGER PRIMARY KEY NOT NULL,
    server INTEGER NOT NULL,
    game INTEGER NOT NULL,
    map TEXT,
    start INTEGER NOT NULL DEFAULT (cast(strftime('%s','now') as int)),
    duration INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS chats (
    id INTEGER PRIMARY KEY NOT NULL,
    player TEXT NOT NULL,
    player_id INTEGER NOT NULL,
    clantag TEXT NOT NULL DEFAULT '',
    lobby INTEGER NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    FOREIGN KEY(lobby) REFERENCES lobbies(id) ON DELETE RESTRICT
);