-- https://github.com/kenn-io/agentsview/commit/9074941171c9d80f191c46c7d0e59e1c9f30e25a
-- MIT; see README.md
--
-- The other parts of a response were looked for only if it has a request's id, which some
-- programs do not write, so its tokens counted more than once.

-- tables
CREATE TABLE candidate_messages (claude_message_id VARCHAR, claude_request_id VARCHAR);
INSERT INTO candidate_messages VALUES ('m1', 'r1'), ('m1', 'r1'), ('m2', ''), ('', ''), ('', 'r9');
CREATE TABLE messages (
    session_id VARCHAR, ordinal INTEGER, claude_message_id VARCHAR, claude_request_id VARCHAR
);
INSERT INTO messages VALUES
    ('s1', 1, 'm1', 'r1'), ('s1', 2, 'm2', ''), ('s2', 1, 'm2', ''), ('s2', 2, '', ''),
    ('s3', 1, 'm3', 'r3'), ('s3', 2, '', 'r9');

-- fixed
WITH peer_keys AS (
    SELECT DISTINCT claude_message_id, claude_request_id
    FROM candidate_messages
    WHERE claude_message_id != ''
)
SELECT m.session_id, m.ordinal
FROM messages m
JOIN peer_keys peer
  ON peer.claude_message_id = m.claude_message_id
 AND peer.claude_request_id = m.claude_request_id;

-- faulty
WITH peer_keys AS (
    SELECT DISTINCT claude_message_id, claude_request_id
    FROM candidate_messages
    WHERE claude_message_id != '' AND claude_request_id != ''
)
SELECT m.session_id, m.ordinal
FROM messages m
JOIN peer_keys peer
  ON peer.claude_message_id = m.claude_message_id
 AND peer.claude_request_id = m.claude_request_id;
