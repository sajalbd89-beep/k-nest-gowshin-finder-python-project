-- K-Nest Goshiwon Finder - schema (SQLite 3). Run on an empty database to create everything.
PRAGMA foreign_keys = ON;

-- One row per neighbourhood. university depends on the area, so it lives here (3NF).
CREATE TABLE IF NOT EXISTS areas (
    name       TEXT PRIMARY KEY,
    university TEXT NOT NULL CHECK (university IN
               ('Konkuk','Sejong','Hanyang','Yonsei','Hongik','Korea','Kyung Hee'))
);

CREATE TABLE IF NOT EXISTS listings (
    id        TEXT PRIMARY KEY,                       -- G001.. (sample) or C001.. (student added)
    name      TEXT NOT NULL CHECK (length(name) BETWEEN 2 AND 60),
    area      TEXT NOT NULL REFERENCES areas(name) ON UPDATE CASCADE ON DELETE RESTRICT,
    station   TEXT NOT NULL DEFAULT '' CHECK (length(station) <= 60),
    rent      INTEGER NOT NULL CHECK (rent BETWEEN 100000 AND 1500000),
    deposit   INTEGER NOT NULL CHECK (deposit BETWEEN 0 AND 5000000),
    minutes   INTEGER NOT NULL CHECK (minutes BETWEEN 1 AND 90),
    room_type TEXT NOT NULL CHECK (room_type IN ('Standard','Window','Private bath')),
    gender    TEXT NOT NULL CHECK (gender IN ('Any','Female only','Male only')),
    bangla    INTEGER NOT NULL DEFAULT 0 CHECK (bangla IN (0,1)),
    meals     INTEGER NOT NULL DEFAULT 0 CHECK (meals IN (0,1)),
    utilities INTEGER NOT NULL DEFAULT 0 CHECK (utilities IN (0,1)),
    min_stay  INTEGER NOT NULL DEFAULT 1 CHECK (min_stay BETWEEN 1 AND 12),
    note      TEXT NOT NULL DEFAULT '' CHECK (length(note) <= 200),
    img       INTEGER NOT NULL DEFAULT 1 CHECK (img BETWEEN 1 AND 6),
    source    TEXT NOT NULL DEFAULT 'sample' CHECK (source IN ('sample','community'))
);

-- Exchange rates. version is used for optimistic locking (prevents lost updates).
CREATE TABLE IF NOT EXISTS rates (
    pair    TEXT PRIMARY KEY CHECK (pair IN ('USD_KRW','BDT_USD')),
    value   REAL NOT NULL,
    updated TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    CHECK ((pair = 'USD_KRW' AND value BETWEEN 800 AND 3000)
        OR (pair = 'BDT_USD' AND value BETWEEN 50 AND 300))
);

-- Indexes for the finder queries (filter by area, rent, distance; sort by rent).
CREATE INDEX IF NOT EXISTS idx_listings_area_rent ON listings (area, rent);
CREATE INDEX IF NOT EXISTS idx_listings_rent      ON listings (rent);
CREATE INDEX IF NOT EXISTS idx_listings_source    ON listings (source);
