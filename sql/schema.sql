CREATE TABLE IF NOT EXISTS applications (
  application_id BIGSERIAL PRIMARY KEY, applied_at TIMESTAMP DEFAULT now(),
  person_age INT, person_income NUMERIC, person_home_ownership TEXT, person_emp_length NUMERIC,
  loan_intent TEXT, loan_grade TEXT, loan_amnt NUMERIC, loan_int_rate NUMERIC,
  cb_person_default_on_file TEXT, cb_person_cred_hist_length INT, loan_status INT);
CREATE TABLE IF NOT EXISTS predictions (
  application_id BIGINT REFERENCES applications, scored_at TIMESTAMP DEFAULT now(),
  default_probability NUMERIC, risk_bucket TEXT, decision TEXT, model_version TEXT);
-- Mart view that Power BI reads (matches the dashboard: intent, grade, age, risk bucket)
CREATE OR REPLACE VIEW mart_default_insights AS
SELECT date_trunc('quarter', a.applied_at) AS qtr, a.loan_intent, a.loan_grade,
       width_bucket(a.person_age, 20, 70, 5) AS age_bucket, p.risk_bucket,
       count(*) AS loans, sum(a.loan_amnt) AS total_amount, avg(a.loan_int_rate) AS avg_rate,
       avg(p.default_probability) AS predicted_default, avg(a.loan_status::numeric) AS actual_default
FROM applications a JOIN predictions p USING (application_id)
GROUP BY 1,2,3,4,5;
