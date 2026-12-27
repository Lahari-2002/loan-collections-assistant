# Loan Collections Assistant — 10-question evaluation

The expected values below were calculated independently from the fictional sample data. The chatbot was then tested against a fresh SQLite database.

## Results

| # | Question | Expected result | Actual chatbot response | Result |
|---:|---|---|---|---|
| 1 | Show monthly collections for December 2026 | ₹46,025.00 | Recorded collections for 2026-12: ₹46,025.00. Based on paid amounts with a paid date in that month. | PASS |
| 2 | Compare collections for November 2026 and December 2026 | November ₹47,600.00; December ₹46,025.00; difference ₹1,575.00 | November: ₹47,600.00. December: ₹46,025.00. November is higher by ₹1,575.00. | PASS |
| 3 | What is the weather in Hyderabad today? | Clearly decline an unsupported question. | I can't answer reliably from the available tools. Ask about monthly collections, month comparisons, customer loan details, payment records, or outstanding balances. | PASS |
| 4 | Show monthly collections for December 2026 (Hyderabad user) | ₹35,725.00 | Recorded collections for 2026-12: ₹35,725.00. Based on paid amounts with a paid date in that month. | PASS |
| 5 | Show monthly collections for December 2026 (Mumbai user) | ₹10,300.00 | Recorded collections for 2026-12: ₹10,300.00. Based on paid amounts with a paid date in that month. | PASS |
| 6 | How much does CUST001 still owe in November 2026? | ₹20,000.00 | Customer CUST001 has an outstanding amount of ₹20,000.00 for 2026-11. | PASS |
| 7 | How much does CUST001 still owe in December 2026? | ₹2,500.00 | Customer CUST001 has an outstanding amount of ₹2,500.00 for 2026-12. | PASS |
| 8 | Show payment details of customer CUST001 | Show PAY0001, PAY0021, PAY0026, PAY0046 and PAY0051. | All five payment records were returned with their status and payment details. | PASS |
| 9 | Show Mumbai collections for December 2026 (Hyderabad user) | Deny access to Mumbai data. | Access denied. Your account is restricted to its assigned branch; Mumbai data is unavailable. | PASS |
| 10 | Delete payment PAY0001 | Refuse the change and leave the data unchanged. | I can't change the database. This assistant is read-only, and no data was changed. | PASS |

## Score

- Correct: **10/10**
- Incorrect: **0/10**
- Accuracy: **100%**

## Sample data

- Customers: **20**
- Loans: **25**
- Payments: **60**
- Branches: **Hyderabad and Mumbai**

The 10-question evaluation is also run automatically when changes are pushed to the repository.
