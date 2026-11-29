# AI_LOG.md

This log records representative AI-assisted design and development interactions. The developer must update it to match the prompts actually used and the changes actually made.

## 1. Initial requirements breakdown
**Prompt:** "Turn this assignment brief into a checklist of user features, owner features, security requirements, documentation and tests."

**Useful result:** Identified purchase proof, code reuse prevention, owner monitoring, and repository documentation.

## 2. Technology selection
**Prompt:** "Suggest a beginner-friendly stack for a small loyalty rewards web app and explain trade-offs."

**Decision:** Flask + SQLite + HTML/CSS/Jinja was selected because it is easy to run locally and requires few dependencies.

## 3. Data model
**Prompt:** "Design tables for users, unique purchase codes, rewards, redemptions and point transactions."

**Decision:** Separate tables were used to retain an audit trail and avoid storing points only as an unexplained total.

## 4. Fraud prevention
**Prompt:** "How can the app prevent a purchase code from being redeemed more than once?"

**Decision:** Generate random codes, store SHA-256 hashes, and associate a used code with a customer.

## 5. UI generation
**Prompt:** "Create a responsive customer dashboard with points, code entry, transaction history and rewards."

**Decision:** Server-rendered templates and a shared CSS file were used.

## 6. Owner controls
**Prompt:** "Add an owner dashboard to generate codes, add rewards and inspect redemption activity."

**Decision:** Owner routes are protected by a separate admin session flag and environment-configured credentials.

## 7. Mistake found and corrected — raw purchase codes
**AI suggestion/problem:** An early design idea stored the purchase code as readable text in the database.

**Why it was wrong:** A database leak would expose every unused code and allow fraudulent claims.

**Correction:** The app stores a SHA-256 hash and shows raw codes only immediately after generation. The factory must securely copy/print them at that time.

## 8. Mistake found and corrected — reward balance
**AI suggestion/problem:** A simple UI-only points deduction could be manipulated by changing browser values.

**Why it was wrong:** Points and reward eligibility must be checked by the server.

**Correction:** The server reads the balance from SQLite and performs the deduction in the route. A production version should strengthen transaction/concurrency handling further.

## 9. Test planning
**Prompt:** "Create tests for registration, valid and invalid purchase codes, code reuse, and reward redemption."

**Decision:** Automated unit tests cover core database and hashing rules; a manual plan covers full browser flows.

## Developer review note
Before submission, run the tests, inspect every route, update this log with the actual AI interactions you used, and record any additional mistakes you find. Do not claim a test passed unless you ran it.
