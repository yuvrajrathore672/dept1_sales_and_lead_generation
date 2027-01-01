CREATE TABLE IF NOT EXISTS leads(
    id SERIAL PRIMARY KEY,
    company_name TEXT NOT NULL,
    website TEXT,
    business_type TEXT,             
    city TEXT,
    contact TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    rule_score INT,
    verified_by_intern BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS research(
    id SERIAL PRIMARY KEY,
    lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    summary TEXT NOT NULL,
    source TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS proposals (
    id SERIAL PRIMARY KEY,
    lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    proposed_price INT,
    draft_text TEXT NOT NULL,
    lead_approved BOOLEAN NOT NULL DEFAULT FALSE,
    approved_by TEXT
);

CREATE TABLE IF NOT EXISTS followups (
    id SERIAL PRIMARY KEY,
    lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    proposal_id INT REFERENCES proposals(id) ON DELETE SET NULL,
    due_date DATE NOT NULL,
    draft_message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending_review'
);


CREATE TABLE IF NOT EXISTS scraped(
    id SERIAL PRIMARY KEY,
    lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    content TEXT NOT NULL
);

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks(
    id SERIAL PRIMARY KEY,
    lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL
);