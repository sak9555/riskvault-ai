# RiskVault Credit Policy (demo)

## Debt-to-income and payment burden
The maximum loan-to-income ratio (loan amount divided by annual income) is 35%. Applications above 35% need manual review. Above 50% the application is normally declined because repayment is unlikely to be sustainable.

## Loan grades
Grades A and B are low risk and are approved automatically when the predicted default probability is below the cutoff. Grade C is medium risk and needs a stable income. Grades D and E are high risk and need either a lower loan amount or a longer credit history. Grades F and G are very high risk and are declined unless there is strong supporting evidence.

## Approval cutoff
Applications are approved when the calibrated default probability is below the profit-optimal cutoff, currently about 35 to 38 percent. The cutoff was chosen on validation data to maximise portfolio profit using a 60 percent loss given default and interest income over the loan term.

## Prior defaults
A prior default on a credit bureau file is a strong negative. Such applicants need a lower loan amount, a higher income buffer, and cannot be approved in risk buckets HIGH or VERY_HIGH.

## Credit history and employment
A credit history shorter than 3 years or employment shorter than 1 year raises uncertainty. These applicants may be approved only for smaller loans. Longer history and stable employment lower the predicted risk.

## Interest rate and loan size
Higher interest rates reflect higher assessed risk but also raise the repayment burden. Large loan amounts relative to income are the most common reason for decline. Reducing the loan amount is the fastest way to improve an application.

## Risk buckets
LOW risk is below 10 percent default probability. MEDIUM is 10 to 25 percent. HIGH is 25 to 45 percent. VERY_HIGH is above 45 percent. VERY_HIGH applications are declined.

## How to improve a declined application
Reduce the loan amount so that it is below 35 percent of annual income, add a co-applicant with income, build a longer credit history, clear any prior defaults, or choose a shorter term. Reapply after at least 3 months.

## Fairness and compliance
Gender is never used as a model input. Decisions are audited for disparate impact using the four-fifths rule, comparing approval rates across groups such as age bands. Every decline must come with the main reasons in plain language.

## Model monitoring
Input drift is tracked with the Population Stability Index. A PSI below 0.1 is stable, 0.1 to 0.25 needs watching, and above 0.25 triggers model retraining.
