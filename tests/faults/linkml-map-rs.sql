-- https://github.com/ABorakati/linkml-map-rs/commit/b147c9558f91e0f40c0ded4289ca4b5c09943607
-- Apache-2.0; see LICENSE-Apache-2.0
-- This file was changed: README.md says how the query differs from the project's.
--
-- A row of the lookup table that is there twice gave the patient twice.

-- tables
CREATE TABLE RawPatient (patient_id VARCHAR);
INSERT INTO RawPatient VALUES ('p1'), ('p2'), ('p3'), ('p4');
CREATE TABLE Demographics (patient_id VARCHAR, age INTEGER);
INSERT INTO Demographics VALUES
    ('p1', 40), ('p1', 40), ('p2', 51), ('p3', 62), ('p3', 62), ('p3', 62), ('p5', 70);

-- fixed
SELECT RawPatient.patient_id AS pid, demo.age AS age
FROM RawPatient
LEFT JOIN (SELECT * FROM Demographics QUALIFY row_number() OVER (PARTITION BY patient_id) = 1) AS demo ON RawPatient.patient_id = demo.patient_id;

-- faulty
SELECT RawPatient.patient_id AS pid, demo.age AS age
FROM RawPatient
LEFT JOIN Demographics AS demo ON RawPatient.patient_id = demo.patient_id;
