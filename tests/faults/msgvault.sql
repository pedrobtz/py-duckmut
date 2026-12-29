-- https://github.com/kenn-io/msgvault/commit/5b4c2e831fb548629a6e1b66240ba774eb6490ca
-- MIT; see README.md
--
-- A message to somebody who is also in its Cc counted twice for that person.

-- tables
CREATE TABLE msg (id BIGINT, size_estimate BIGINT);
INSERT INTO msg VALUES (1, 500), (2, 500), (3, 90), (4, 7);
CREATE TABLE p (id BIGINT, email_address VARCHAR);
INSERT INTO p VALUES (1, 'ann@x.org'), (2, 'bob@x.org'), (3, NULL);
CREATE TABLE mr (message_id BIGINT, participant_id BIGINT, recipient_type VARCHAR);
INSERT INTO mr VALUES
    (1, 1, 'to'), (2, 1, 'to'), (2, 1, 'cc'), (3, 2, 'to'), (3, 1, 'from'), (4, 2, 'bcc'),
    (4, 2, 'cc'), (4, 3, 'to');

-- fixed
SELECT p.email_address AS key, COUNT(*) AS count, COALESCE(SUM(msg.size_estimate), 0) AS total_size
FROM msg
JOIN (
    SELECT message_id, participant_id FROM mr
    WHERE recipient_type IN ('to', 'cc', 'bcc')
    GROUP BY message_id, participant_id
) r ON r.message_id = msg.id
JOIN p ON p.id = r.participant_id
WHERE p.email_address IS NOT NULL
GROUP BY p.email_address
ORDER BY count DESC, key;

-- faulty
SELECT p.email_address AS key, COUNT(*) AS count, COALESCE(SUM(msg.size_estimate), 0) AS total_size
FROM msg
JOIN mr r ON r.message_id = msg.id AND r.recipient_type IN ('to', 'cc', 'bcc')
JOIN p ON p.id = r.participant_id
WHERE p.email_address IS NOT NULL
GROUP BY p.email_address
ORDER BY count DESC, key;
