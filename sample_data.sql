
USE eduswap;

INSERT INTO students (name, email, password_hash, account_status)
VALUES
('Asha Demo', 'asha.demo@eduswap.test', 'demo_hash', 'active'),
('Ravi Demo', 'ravi.demo@eduswap.test', 'demo_hash', 'active'),
('Meera Demo', 'meera.demo@eduswap.test', 'demo_hash', 'active');

INSERT INTO student_profiles (student_id, college, department, semester, preferred_mode, availability, location)
SELECT student_id, 'Demo College', 'CSE', '5th Semester', 'online', 'Evening', 'Bengaluru'
FROM students
WHERE email IN ('asha.demo@eduswap.test', 'ravi.demo@eduswap.test', 'meera.demo@eduswap.test')
AND NOT EXISTS (
    SELECT 1 FROM student_profiles sp
    WHERE sp.student_id = students.student_id
);

INSERT INTO skills (skill_name, category, description)
SELECT 'Python', 'Programming', 'Python programming'
WHERE NOT EXISTS (SELECT 1 FROM skills WHERE skill_name = 'Python');

INSERT INTO skills (skill_name, category, description)
SELECT 'SQL', 'Database', 'SQL database skills'
WHERE NOT EXISTS (SELECT 1 FROM skills WHERE skill_name = 'SQL');

INSERT INTO skills (skill_name, category, description)
SELECT 'Power BI', 'Analytics', 'Data visualization and analytics'
WHERE NOT EXISTS (SELECT 1 FROM skills WHERE skill_name = 'Power BI');

INSERT INTO skills (skill_name, category, description)
SELECT 'Web Development', 'Development', 'Website development'
WHERE NOT EXISTS (SELECT 1 FROM skills WHERE skill_name = 'Web Development');

INSERT INTO student_skills (student_id, skill_id, skill_type, proficiency_level, interest_level)
SELECT st.student_id, sk.skill_id, data.skill_type, 'intermediate', 'high'
FROM (
    SELECT 'asha.demo@eduswap.test' AS email, 'Python' AS skill, 'teach' AS skill_type
    UNION ALL SELECT 'asha.demo@eduswap.test', 'SQL', 'teach'
    UNION ALL SELECT 'asha.demo@eduswap.test', 'Power BI', 'learn'
    UNION ALL SELECT 'ravi.demo@eduswap.test', 'Power BI', 'teach'
    UNION ALL SELECT 'ravi.demo@eduswap.test', 'Web Development', 'teach'
    UNION ALL SELECT 'ravi.demo@eduswap.test', 'Python', 'learn'
    UNION ALL SELECT 'meera.demo@eduswap.test', 'SQL', 'teach'
    UNION ALL SELECT 'meera.demo@eduswap.test', 'Power BI', 'learn'
) AS data
JOIN students st ON st.email = data.email
JOIN skills sk ON sk.skill_name = data.skill
WHERE NOT EXISTS (
    SELECT 1 FROM student_skills ss
    WHERE ss.student_id = st.student_id
      AND ss.skill_id = sk.skill_id
      AND ss.skill_type = data.skill_type
);
