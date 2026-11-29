# ASSUMPTIONS.md

The assignment leaves some business rules open. The following assumptions make the prototype testable.

| Requirement gap | Assumption selected | Reason |
|---|---|---|
| How purchase is proven | Each physical box contains a unique code printed on an insert/label. | It is simple for customers and works without uploading receipts. |
| Code format | Random 12-character uppercase alphanumeric code. | Random codes are harder to guess than sequential numbers. |
| Points per product | The owner chooses the points value when generating a batch. | Different product lines can have different values. |
| Code reuse | A code can be redeemed once globally. | Prevents the same box code being shared among many accounts. |
| Customer identity | Customer account uses name, email and password. | Points remain associated with an account across visits. |
| Email verification | Not implemented in this educational prototype. | It needs an email service and credentials not provided in the brief. |
| Fraud controls | Store code hashes, reject used codes, throttle repeated attempts by IP. | Reduces accidental reuse and basic guessing attempts. |
| Reward catalogue | Factory owner can add rewards and enable/disable them. | The factory controls what customers can redeem. |
| Reward fulfilment | App records redemption; factory staff fulfil it separately. | Physical delivery/inventory integration was not specified. |
| Points expiry | Points do not expire in this prototype. | No expiry policy was provided. |
| Refunds/returns | A redeemed purchase code is not automatically reversed after a return. | Return integration was not specified; owner should handle exceptional cases outside the prototype. |
| Owner access | One owner account is configured using environment variables. | Multi-staff roles were not requested. |
| Currency and location | No currency conversion or geographic restriction is applied. | The brief does not specify region or currency. |
| Data retention | Customer and transaction records remain until database maintenance. | No retention period was specified. |
| Simultaneous use | SQLite and conditional checks are suitable for a classroom demo, not high-volume production. | Production requires stronger transaction/concurrency design and load testing. |

## Risks and future improvements
- A code printed inside a box can be copied before purchase if packaging is not tamper-evident. Use scratch-off labels or sealed inserts.
- IP throttling is in-process/database based and can be bypassed by distributed IPs. Use a persistent rate limiter and monitoring in production.
- Email verification, password reset, admin MFA, staff roles and customer data export/deletion should be added before real-world use.
- Use a unique, non-guessable code per physical unit and keep generated raw codes securely during printing/fulfilment.
