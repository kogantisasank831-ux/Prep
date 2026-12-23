CREATE TABLE loans (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL,
    item_code TEXT NOT NULL,
    due_on TEXT NOT NULL,
    renewals INTEGER NOT NULL DEFAULT 0,
    returned_on TEXT
);

CREATE TABLE holds (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL,
    item_code TEXT NOT NULL,
    ready_on TEXT
);

CREATE TABLE charges (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL,
    pence INTEGER NOT NULL,
    reason TEXT NOT NULL
);

CREATE INDEX loans_by_due ON loans (due_on);
