# Test Plan

## Automated tests
Run: `python -m unittest discover -s tests -v`

The test file checks:
- Passwords are hashed and can be verified.
- Purchase code hashing normalizes case and surrounding spaces.
- A stored purchase-code hash is not the original code.
- The database uniqueness rule rejects duplicate code hashes and an unused code can be assigned once.

## Manual test cases

| ID | Scenario | Steps | Expected result |
|---|---|---|---|
| M01 | Customer registration | Register with name, email and password of 8+ characters | Account is created |
| M02 | Duplicate email | Register again with same email | Friendly error; no duplicate account |
| M03 | Customer login | Log in with correct credentials | Customer dashboard opens |
| M04 | Wrong password | Log in with incorrect password | Login rejected |
| M05 | Valid purchase code | Owner creates code; customer submits it | Points increase by configured amount |
| M06 | Invalid code | Submit random code | No points awarded |
| M07 | Reuse code | Submit already-used code from same/other account | Rejected; no extra points |
| M08 | Too many attempts | Submit more than 5 codes within 10 minutes from same IP | Further attempts are temporarily blocked |
| M09 | Insufficient points | Redeem a reward costing more than balance | Redemption rejected |
| M10 | Successful redemption | Redeem affordable active reward | Points deducted and redemption recorded |
| M11 | Owner login | Open owner login and enter configured credentials | Owner dashboard opens |
| M12 | Owner code generation | Generate a batch within allowed limits | Raw codes shown once; hashes stored |
| M13 | Reward management | Add reward and disable/enable it | Reward availability changes |
| M14 | Unauthorized owner page | Visit `/owner` without owner login | Redirected to owner login |

## Results record
Do not mark tests as passed until they have actually been run. Record date, environment, pass/fail and notes here before submission.

| Date | Test | Result | Notes |
|---|---|---|---|
| To be completed by student | Automated suite | Not run yet | Run the command above |
| To be completed by student | Manual cases M01–M14 | Not run yet | Test in browser |
