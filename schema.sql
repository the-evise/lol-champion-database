PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS champions (
 id TEXT PRIMARY KEY, riot_id INTEGER UNIQUE NOT NULL, name TEXT NOT NULL, title TEXT,
 region TEXT, summary TEXT, motivation TEXT, range_type TEXT,
 difficulty INTEGER, damage INTEGER, toughness INTEGER, control INTEGER,
 mobility INTEGER, utility INTEGER, record_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS champion_roles (
 champion_id TEXT REFERENCES champions(id), role TEXT, source_kind TEXT,
 PRIMARY KEY(champion_id,role,source_kind)
);
CREATE TABLE IF NOT EXISTS champion_themes (
 champion_id TEXT REFERENCES champions(id), theme TEXT, evidence TEXT,
 PRIMARY KEY(champion_id,theme)
);
CREATE TABLE IF NOT EXISTS related_champions (
 champion_id TEXT REFERENCES champions(id), related_id TEXT, related_name TEXT, relation_kind TEXT,
 PRIMARY KEY(champion_id,related_name)
);
CREATE TABLE IF NOT EXISTS champion_resources (
 champion_id TEXT REFERENCES champions(id), type TEXT, title TEXT, url TEXT, review_status TEXT
);
CREATE TABLE IF NOT EXISTS abilities (
 champion_id TEXT REFERENCES champions(id), slot TEXT, name TEXT, record_json TEXT,
 PRIMARY KEY(champion_id,slot)
);
CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY, kind TEXT, url TEXT, record_json TEXT);
CREATE TABLE IF NOT EXISTS champion_phases (
 champion_id TEXT NOT NULL REFERENCES champions(id),
 role TEXT NOT NULL CHECK(role IN ('top','jungle','mid','bottom','support')),
 phase TEXT NOT NULL CHECK(phase IN ('early','mid','late')),
 potential TEXT NOT NULL CHECK(potential IN ('low','medium','high')),
 summary TEXT NOT NULL,
 source_url TEXT NOT NULL,
 reviewed_at TEXT NOT NULL,
 PRIMARY KEY(champion_id,role,phase)
);
CREATE INDEX IF NOT EXISTS phase_potential_lookup ON champion_phases(phase,potential,role);
CREATE TABLE IF NOT EXISTS champion_combat_patterns (
 champion_id TEXT NOT NULL REFERENCES champions(id),
 role TEXT NOT NULL CHECK(role IN ('top','jungle','mid','bottom','support')),
 tag TEXT NOT NULL CHECK(tag IN ('poke','short_trades','burst','extended_fights','all_in','engage','pick','peel','ally_enabling','zone_control')),
 prominence TEXT NOT NULL CHECK(prominence IN ('primary','secondary')),
 confidence TEXT NOT NULL CHECK(confidence IN ('high','medium')),
 condition TEXT,
 evidence TEXT NOT NULL,
 source_url TEXT NOT NULL,
 source_locator TEXT NOT NULL,
 source_evidence_sha256 TEXT NOT NULL,
 reviewed_at TEXT NOT NULL,
 PRIMARY KEY(champion_id,role,tag)
);
CREATE INDEX IF NOT EXISTS combat_tag_lookup ON champion_combat_patterns(tag,role);
CREATE UNIQUE INDEX IF NOT EXISTS combat_primary_lookup ON champion_combat_patterns(champion_id,role) WHERE prominence='primary';
CREATE INDEX IF NOT EXISTS roles_lookup ON champion_roles(role,source_kind);
CREATE TABLE IF NOT EXISTS champion_teammate_dependence (
 champion_id TEXT NOT NULL REFERENCES champions(id),
 role TEXT NOT NULL CHECK(role IN ('top','jungle','mid','bottom','support')),
 rating TEXT NOT NULL CHECK(rating IN ('low','medium','high')),
 confidence TEXT NOT NULL CHECK(confidence IN ('low','medium','high')),
 rationale TEXT NOT NULL,
 condition TEXT,
 needs_json TEXT NOT NULL,
 evidence_json TEXT NOT NULL,
 reviewed_at TEXT NOT NULL,
 PRIMARY KEY(champion_id,role)
);
CREATE INDEX IF NOT EXISTS teammate_dependence_lookup ON champion_teammate_dependence(rating,role);

CREATE TABLE IF NOT EXISTS champion_team_contributions (
 champion_id TEXT NOT NULL REFERENCES champions(id),
 role TEXT NOT NULL CHECK(role IN ('top','jungle','mid','bottom','support')),
 tag TEXT NOT NULL CHECK(tag IN ('initiation','frontline','peel','ally_enabling','pick_setup','burst_damage','sustained_damage','backline_access','ranged_pressure','area_control','objective_taking','siege_pressure','side_lane_pressure','vision_information')),
 prominence TEXT NOT NULL CHECK(prominence IN ('primary','secondary')),
 confidence TEXT NOT NULL CHECK(confidence IN ('high','medium')),
 condition TEXT,
 mechanism TEXT,
 evidence TEXT NOT NULL,
 source_url TEXT NOT NULL,
 source_locator TEXT NOT NULL,
 source_evidence_sha256 TEXT NOT NULL,
 source_reviewed_at TEXT NOT NULL,
 evidence_origin TEXT NOT NULL,
 reviewed_at TEXT NOT NULL,
 PRIMARY KEY(champion_id,role,tag),
 CHECK((tag='objective_taking' AND mechanism IS NOT NULL AND mechanism IN ('finishing_tool','damage_speed')) OR (tag!='objective_taking' AND mechanism IS NULL))
);
CREATE INDEX IF NOT EXISTS team_contribution_lookup ON champion_team_contributions(tag,role);
CREATE UNIQUE INDEX IF NOT EXISTS team_primary_lookup ON champion_team_contributions(champion_id,role) WHERE prominence='primary';
CREATE INDEX IF NOT EXISTS themes_lookup ON champion_themes(theme);
CREATE VIEW IF NOT EXISTS role_candidates AS
 SELECT c.id,c.name,r.role,c.difficulty,c.damage,c.toughness,c.control,c.mobility,c.utility
 FROM champions c JOIN champion_roles r ON c.id=r.champion_id WHERE r.source_kind='client';
