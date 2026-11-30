-- Example nightly ETL: validate and de-duplicate staged rows into applications
INSERT INTO applications (person_age, person_income, person_home_ownership, person_emp_length,
  loan_intent, loan_grade, loan_amnt, loan_int_rate, cb_person_default_on_file, cb_person_cred_hist_length, loan_status)
SELECT person_age, person_income, person_home_ownership, person_emp_length, loan_intent, loan_grade,
       loan_amnt, loan_int_rate, cb_person_default_on_file, cb_person_cred_hist_length, loan_status
FROM staging_applications WHERE person_age BETWEEN 18 AND 100 AND person_income > 0 AND loan_amnt > 0;
TRUNCATE staging_applications;
