# SplitStack: User Stories (v1.3)

## Personas
- **Visitor**: someone who isn't signed in yet
- **Invitee**: someone who got an invite email (may or may not have an account)
- **Member**: a user who belongs to one or more groups
- **Group admin**: the member who created the group, or was promoted to admin
- **Trip planner**: a member who adds or edits the plan of a trip group (any member by default)

## Priority key
- **MVP**: needed for the first deployable version
- **V2**: added after the MVP works end to end

## How to read the acceptance criteria
Each story has numbered acceptance criteria (AC) in **Given / When / Then** form:
- **Given** the starting situation
- **When** the action the user (or the system) takes
- **Then** the result that must be true

Each AC should become at least one automated test. Name the test after the AC id (for example `AC_3_1_2_equalSplitAssignsLeftoverCents`) so a reviewer can trace every requirement to its test. Status codes are listed where the AC is checked through the API.

A story is **done** when every AC passes in automated tests, the endpoint appears in Swagger, and the React screen for it works against the real API.

## Change log
- v1.3: Every story now has numbered Given/When/Then acceptance criteria. Technical details moved to "Notes" under each story.
- v1.2: New Epic 7, trip planning. A trip's planned items produce a baseline budget automatically, and real expenses are compared against it. Expenses get a category (US-3.9).
- v1.1: Invites now go out by email. People without an account get a link that takes them to sign up and joins them to the group automatically (US-2.2a–2.2c, all MVP).

---

## Epic 1: Accounts and authentication

### US-1.1 Sign up (MVP)
As a visitor, I want to create an account with my name, email and password so that I can start tracking shared expenses.

**Acceptance criteria**
- **AC-1.1.1 Successful sign-up.** Given I am a visitor, when I submit a name, a valid email and a valid password, then my account is created, I am logged in, and I land on my dashboard (201 Created).
- **AC-1.1.2 Duplicate email.** Given an account already exists for `sam@mail.com`, when I sign up with `sam@mail.com` (in any letter case), then sign-up fails with "An account with this email already exists" (409 Conflict).
- **AC-1.1.3 Password rules.** Given I am signing up, when my password is shorter than 8 characters, then sign-up fails and the password field shows the rule (400 Bad Request).
- **AC-1.1.4 Field validation.** Given I am signing up, when the name is blank or the email is not a valid email address, then sign-up fails and each invalid field shows its own error message (400).
- **AC-1.1.5 Password never stored in plain text.** Given an account was created, when the `users` table is read, then the password column holds a BCrypt hash, not the password.

**Notes:** emails are stored in lowercase so uniqueness doesn't depend on letter case.

### US-1.2 Log in and stay logged in (MVP)
As a member, I want to log in and stay logged in for a while so that I don't have to enter my password every visit.

**Acceptance criteria**
- **AC-1.2.1 Successful login.** Given I have an account, when I log in with the right email and password, then I receive an access token valid for 15 minutes and a refresh token valid for 7 days (200 OK).
- **AC-1.2.2 Wrong credentials.** Given I enter an unknown email or a wrong password, when I log in, then I see the same message "Invalid email or password" in both cases (401 Unauthorized).
- **AC-1.2.3 Silent refresh.** Given my access token has expired but my refresh token is still valid, when the app calls the API, then the app gets a new access token automatically and I am not sent to the login page.
- **AC-1.2.4 Refresh token rotation.** Given I used a refresh token to get a new access token, when that same refresh token is used a second time, then the request is rejected (401).
- **AC-1.2.5 Session ends.** Given my refresh token has expired, when the app tries to refresh, then I am sent to the login page.
- **AC-1.2.6 Protected endpoints.** Given I am not logged in, when I call any endpoint other than sign-up, login, refresh, invite lookup or the API docs, then the request is rejected (401).

### US-1.3 Log out (MVP)
As a member, I want to log out so that nobody else can use my account on a shared device.

**Acceptance criteria**
- **AC-1.3.1 Logout.** Given I am logged in, when I click Log out, then my refresh token is revoked on the server, the tokens are removed from the browser, and I land on the login page (204 No Content).
- **AC-1.3.2 Revoked token rejected.** Given I have logged out, when my old refresh token is used, then the request is rejected (401).

### US-1.4 Set my default currency (V2)
As a member, I want to choose my default currency so that my balances are shown in money I understand.

**Acceptance criteria**
- **AC-1.4.1** Given I am on my profile page, when I choose a currency from the supported list and save, then my dashboard totals are shown in that currency.
- **AC-1.4.2** Given I submit a currency code that isn't supported, when I save, then it fails with a validation error (400).

---

## Epic 2: Groups

### US-2.1 Create a group (MVP)
As a member, I want to create a group (for example "Lisbon Trip" or "Apartment 4B") so that I can track expenses with specific people.

**Acceptance criteria**
- **AC-2.1.1 Create.** Given I am logged in, when I submit a name, an optional description, a base currency and a type (General or Trip), then the group is created and I am its only member and its admin (201).
- **AC-2.1.2 Validation.** Given I am creating a group, when the name is blank or longer than 60 characters, or the currency isn't supported, then creation fails with field errors (400).
- **AC-2.1.3 Trip groups.** Given I created a group of type Trip, when I open it, then I see the Plan tab (Epic 7). General groups don't show it.
- **AC-2.1.4 Base currency is fixed once spending starts.** Given a group already has at least one expense, when someone tries to change its base currency, then the change is rejected (409).

### US-2.2a Invite someone by email (MVP)
As a group admin, I want to invite people to my group by typing their email so that we can share expenses, whether or not they already use SplitStack.

**Acceptance criteria**
- **AC-2.2a.1 Send invite.** Given I am the admin of "Lisbon Trip", when I invite `maya@mail.com`, then a pending invite is saved and Maya receives an email "<my name> invited you to join Lisbon Trip on SplitStack" with a Join group button (201).
- **AC-2.2a.2 Same response for everyone.** Given I invite an email, when the invite is created, then I see "Invite sent" whether or not that email has an account.
- **AC-2.2a.3 Secure token.** Given an invite was created, when the `invitations` table is read, then it holds only a hash of the token, not the token itself, and an expiry 7 days after creation.
- **AC-2.2a.4 Already a member.** Given Maya is already a member, when I invite her, then it fails with "Maya is already in this group" (409).
- **AC-2.2a.5 Already invited.** Given Maya already has a pending invite to this group, when I invite her again, then no second invite is created and I'm offered Resend instead (409).
- **AC-2.2a.6 Only admins.** Given I am a member but not an admin, when I try to invite someone, then it is rejected (403).
- **AC-2.2a.7 Email after commit.** Given saving the invite fails, when the transaction rolls back, then no email is sent.
- **AC-2.2a.8 Email failure.** Given the invite was saved but the email couldn't be sent, when I look at pending invites, then the invite is there and I can resend it.

### US-2.2b Join a group from an invite (MVP)
As an invitee, I want to click the link in the email and end up in the group with as few steps as possible.

**Acceptance criteria**
- **AC-2.2b.1 New user.** Given `maya@mail.com` has no account, when Maya opens a valid invite link, then the sign-up page opens with her email filled in and not editable, and after she signs up she is a member of the group and lands on its page.
- **AC-2.2b.2 Existing user, accepts.** Given Maya has an account, when she opens the link and logs in, then she sees "Join Lisbon Trip?" and, when she clicks Accept, she becomes a member and lands on the group page.
- **AC-2.2b.3 Existing user, declines.** Given Maya sees the join prompt, when she clicks Decline, then she is not added, the invite is marked Declined, and the admin sees that status.
- **AC-2.2b.4 Wrong account.** Given I'm logged in as `alex@mail.com`, when I open an invite sent to `maya@mail.com`, then I see "This invite was sent to maya@mail.com. Log out and sign in with that email" and I'm not added (403).
- **AC-2.2b.5 Invalid link.** Given an invite is expired, cancelled, declined or already used, when its link is opened, then a page says "This invite is no longer valid. Ask the group admin to send a new one" (410 Gone).
- **AC-2.2b.6 Single use.** Given an invite was accepted, when the same link is opened again, then AC-2.2b.5 applies.

### US-2.2c Manage pending invites (MVP)
As a group admin, I want to see who hasn't joined yet and resend or cancel their invites.

**Acceptance criteria**
- **AC-2.2c.1 List.** Given my group has pending invites, when I open the Members page, then I see each invited email, its status (Pending, Expired, Declined) and the date it was sent.
- **AC-2.2c.2 Resend.** Given an invite is pending or expired, when I click Resend, then a new email is sent with a new link, the expiry is reset to 7 days, and the old link stops working.
- **AC-2.2c.3 Cancel.** Given an invite is pending, when I click Cancel, then it disappears from the list and its link stops working immediately.
- **AC-2.2c.4 Rate limit (V2).** Given I have sent 20 invites in the past hour, when I send another, then it is rejected with "Too many invites, try again later" (429).

### US-2.3 See my groups (MVP)
As a member, I want a list of my groups with my balance in each so that I can see where I stand at a glance.

**Acceptance criteria**
- **AC-2.3.1 List.** Given I belong to 3 groups, when I open My groups, then I see exactly those 3 groups, each with its name, type and my balance in its base currency.
- **AC-2.3.2 Balance wording.** Given my balance in a group is +$25.00, then it shows "you are owed $25.00" in green. Given it is −$25.00, then it shows "you owe $25.00" in red. Given it is $0.00, then it shows "settled up".
- **AC-2.3.3 Privacy.** Given groups exist that I'm not in, when I open My groups, then none of them appear.
- **AC-2.3.4 Empty state.** Given I'm in no groups, then I see a "Create your first group" button.
- **AC-2.3.5 Invites on top (V2).** Given I have pending invites, then they appear above my groups with Accept / Decline buttons.

### US-2.4 Remove a member (MVP)
As a group admin, I want to remove a member so that people who left the trip or the apartment don't clutter the group.

**Acceptance criteria**
- **AC-2.4.1 Remove.** Given a member's balance is $0.00, when I remove them, then they are no longer in the group and the group no longer appears in their list (204).
- **AC-2.4.2 Unsettled balance.** Given a member's balance isn't zero, when I try to remove them, then it fails with "Sam still owes $12.50. Settle up before removing" (409).
- **AC-2.4.3 Only admins.** Given I am not an admin, when I try to remove a member, then it is rejected (403).
- **AC-2.4.4 History kept.** Given a removed member took part in past expenses, when anyone views those expenses, then the removed member's name and share still appear.
- **AC-2.4.5 Last admin.** Given I am the only admin, when I try to remove myself, then it is rejected with "Make someone else admin first" (409).

### US-2.5 Leave a group (V2)
As a member, I want to leave a group once my balance is zero.

**Acceptance criteria**
- **AC-2.5.1** Given my balance is $0.00, when I click Leave group and confirm, then I'm no longer a member.
- **AC-2.5.2** Given my balance isn't zero, when I try to leave, then it fails and shows what I owe or am owed (409).
- **AC-2.5.3** Given I am the only admin and other members remain, when I try to leave, then it fails with "Make someone else admin first" (409).

### US-2.6 Promote another admin (V2)
As a group admin, I want to make another member an admin so that I'm not the only one managing the group.

**Acceptance criteria**
- **AC-2.6.1** Given I am an admin, when I promote a member, then they get every admin permission immediately.
- **AC-2.6.2** Given I am not an admin, when I try to promote someone, then it is rejected (403).

---

## Epic 3: Expenses

### US-3.1 Add an expense split equally (MVP)
As a member, I want to add an expense (description, amount, who paid, who shares it) split equally so that everyone pays their fair share.

**Acceptance criteria**
- **AC-3.1.1 Equal split.** Given a group with Alex, Sam and Maya, when Alex adds "Groceries", $90.00, paid by Alex, shared by all three, then each person's share is $30.00 (201).
- **AC-3.1.2 Leftover cents.** Given a $10.00 expense shared by 3 people, when it is saved, then the shares are $3.34, $3.33 and $3.33, and the extra cent goes to the first participant in a fixed order (for example by user id), so the result is always the same.
- **AC-3.1.3 Shares add up.** Given any expense, when it is saved, then the shares add up exactly to the total.
- **AC-3.1.4 Balances updated.** Given AC-3.1.1, when the expense is saved, then Alex's balance goes up by $60.00 and Sam's and Maya's each go down by $30.00.
- **AC-3.1.5 Amount rules.** Given I am adding an expense, when the amount is zero, negative, has more than 2 decimal places, or is over $1,000,000, then it fails with a field error (400).
- **AC-3.1.6 Members only.** Given the payer or any participant isn't a member of the group, when I save, then it fails (400).
- **AC-3.1.7 Required fields.** Given the description is blank or no participant is selected, when I save, then it fails with field errors (400).
- **AC-3.1.8 Date.** Given I don't pick a date, when I save, then the expense date is today. Given I pick a date more than 1 day in the future, then it fails (400).

**Notes:** all money uses `BigDecimal` with scale 2 and `RoundingMode.DOWN` for the base share, then the leftover cents are handed out one at a time.

### US-3.2 Split by exact amounts (MVP)
As a member, I want to enter exactly how much each person owes so that uneven bills (one person ordered more) are fair.

**Acceptance criteria**
- **AC-3.2.1 Exact split.** Given a $100.00 expense, when I enter Alex $50.00, Sam $30.00, Maya $20.00, then those are exactly the saved shares.
- **AC-3.2.2 Must match total.** Given a $100.00 expense, when the amounts add up to $95.00, then it fails with "Shares add up to $95.00, but the total is $100.00" (400).
- **AC-3.2.3 No negatives.** Given I enter a negative share, when I save, then it fails (400). A share of $0.00 is allowed.

### US-3.3 Split by percentage (MVP)
As a member, I want to split an expense by percentages so that, for example, the person with the bigger room pays 60% of rent.

**Acceptance criteria**
- **AC-3.3.1 Percentage split.** Given $1,500.00 rent, when I enter Alex 60% and Sam 40%, then the shares are $900.00 and $600.00.
- **AC-3.3.2 Must total 100.** Given the percentages add up to anything other than 100, when I save, then it fails with "Percentages add up to 95%, they must add up to 100%" (400).
- **AC-3.3.3 Rounding.** Given $100.00 split 33.33% / 33.33% / 33.34%, when it is saved, then the shares add up exactly to $100.00 (leftover cents handled as in AC-3.1.2).
- **AC-3.3.4 Precision.** Given a percentage has more than 2 decimal places, when I save, then it fails (400).

### US-3.4 Preview the split (MVP)
As a member, I want to see each person's share live while I fill in the form so that I can catch mistakes before saving.

**Acceptance criteria**
- **AC-3.4.1 Live preview.** Given I'm filling in the expense form, when I change the amount, the split type, the participants or any share, then each person's share updates on screen without saving.
- **AC-3.4.2 Same maths as the server.** Given any input, when I save, then the saved shares match the preview exactly.
- **AC-3.4.3 Remaining amount.** Given I'm using exact amounts or percentages, then the form shows how much (or what %) is left to assign, and Save is disabled until it reaches zero.

### US-3.5 Edit or delete an expense (MVP)
As the member who created an expense, or as an admin, I want to edit or delete it so that I can fix mistakes.

**Acceptance criteria**
- **AC-3.5.1 Edit.** Given I created an expense, when I change its amount and save, then the shares and every affected balance are recalculated (200).
- **AC-3.5.2 Delete.** Given I created an expense, when I delete it and confirm, then it disappears from the list and balances return to what they would be without it (204).
- **AC-3.5.3 Permissions.** Given I am neither the creator nor an admin, when I try to edit or delete the expense, then it is rejected (403).
- **AC-3.5.4 Simultaneous edits.** Given Alex and Sam both opened the same expense, when Alex saves first and then Sam saves, then Sam's save fails with "This expense was changed by someone else. Reload to see the latest version" and Alex's changes are kept (409).
- **AC-3.5.5 Same validation.** Given I'm editing, then every rule from US-3.1 to US-3.3 applies.

**Notes:** optimistic locking with `@Version`. The client sends the version it loaded.

### US-3.6 View expense history (MVP)
As a member, I want a paginated list of a group's expenses, newest first, so that I can review what was spent.

**Acceptance criteria**
- **AC-3.6.1 Order.** Given a group has expenses, when I open the Expenses tab, then they are listed by expense date, newest first, each with description, amount, payer, category and my share.
- **AC-3.6.2 Pagination.** Given a group has 45 expenses, when I open the list, then I see 20, and I can load the next 20 and then the last 5.
- **AC-3.6.3 Members only.** Given I'm not a member, when I request the list, then it is rejected (see US-6.1).
- **AC-3.6.4 Filters (V2).** Given I filter by a date range or a payer, then only matching expenses are shown.

### US-3.7 Attach a receipt (V2)
As a member, I want to upload a photo of the receipt so that others can verify the expense.

**Acceptance criteria**
- **AC-3.7.1** Given I'm adding or editing an expense, when I upload a JPG, PNG or WEBP up to 5 MB, then it is attached and a thumbnail appears on the expense.
- **AC-3.7.2** Given the file is another type or larger than 5 MB, when I upload it, then it is rejected (400 or 413).
- **AC-3.7.3** Given I'm a member, when I open the receipt, then it loads from a signed link that expires within 15 minutes. Given I'm not a member, then I can't get a link (403).

### US-3.8 Add an expense in another currency (V2)
As a member on a trip, I want to enter an expense in the local currency so that I don't have to convert it by hand.

**Acceptance criteria**
- **AC-3.8.1** Given the group's base currency is CAD, when I add €50.00 dated May 12, then it is converted with the EUR→CAD rate for May 12, and both amounts are saved and shown.
- **AC-3.8.2** Given no rate exists for that date, then the most recent earlier rate is used and the expense shows which date's rate was used.
- **AC-3.8.3** Given a rate was used, when rates are updated later, then the expense's converted amount doesn't change.

### US-3.9 Categorize an expense (MVP)
As a member, I want to give each expense a category so that spending can be compared with the trip plan.

**Acceptance criteria**
- **AC-3.9.1 Choose.** Given I'm adding an expense, when I pick one of Accommodation, Transport, Food & drink, Activities, Shopping or Other, then it is saved with that category.
- **AC-3.9.2 Default.** Given I don't pick one, when I save, then the category is Other.
- **AC-3.9.3 From the plan.** Given I create an expense from a planned item (US-7.5), then its category is the planned item's category (I can still change it).
- **AC-3.9.4 Invalid value.** Given the API receives a category that isn't on the list, then it fails (400).

---

## Epic 4: Balances and settling up

### US-4.1 See who owes whom (MVP)
As a member, I want to see each person's net balance in a group so that I know who is owed money and who owes it.

**Acceptance criteria**
- **AC-4.1.1 Net balance.** Given Alex paid $90.00 shared equally by Alex, Sam and Maya, when I open Balances, then Alex is +$60.00, Sam −$30.00 and Maya −$30.00.
- **AC-4.1.2 Zero sum.** Given any group, then all members' balances add up to exactly $0.00.
- **AC-4.1.3 Payments count.** Given Sam recorded a $30.00 payment to Alex, then Sam is $0.00 and Alex +$30.00.
- **AC-4.1.4 Always current.** Given an expense or payment is added, edited or deleted, when I reload Balances, then the change is reflected.

### US-4.2 See the simplest way to settle (MVP)
As a member, I want the app to suggest the fewest payments needed to settle the group so that we don't have to send money back and forth.

**Acceptance criteria**
- **AC-4.2.1 Chain.** Given A owes B $10.00 and B owes C $10.00, when I open Settle up, then the only suggestion is "A pays C $10.00".
- **AC-4.2.2 Settles everyone.** Given any set of balances, when every suggested payment is made, then every balance is $0.00.
- **AC-4.2.3 At most n − 1 payments.** Given a group where n people have a non-zero balance, then there are at most n − 1 suggested payments.
- **AC-4.2.4 All settled.** Given every balance is $0.00, then the page says "Everyone is settled up" and shows no suggestions.
- **AC-4.2.5 Deterministic.** Given the same balances, when the page is loaded twice, then the suggestions are the same both times.

**Notes:** greedy algorithm: repeatedly match the biggest debtor with the biggest creditor. Unit-test it with chains, cycles and random balances (property-style test for AC-4.2.2).

### US-4.3 Record a payment (MVP)
As a member, I want to record that I paid someone back so that our balances reflect it.

**Acceptance criteria**
- **AC-4.3.1 Record.** Given I owe Alex $30.00, when I record a $30.00 payment to Alex, then my balance becomes $0.00 and Alex's goes down by $30.00 (201).
- **AC-4.3.2 From a suggestion.** Given a suggestion "Sam pays Alex $30.00", when Sam clicks Mark as paid, then the payment form opens pre-filled with Alex and $30.00.
- **AC-4.3.3 Too much.** Given I owe Alex $30.00, when I try to record $40.00, then it fails with "You only owe Alex $30.00" (400). (V2: allow it with a warning.)
- **AC-4.3.4 Validation.** Given the amount is zero or negative, or the receiver is me or not in the group, then it fails (400).
- **AC-4.3.5 Visible to both.** Given a payment was recorded, then both people see it in the group history with date, amount and who recorded it.
- **AC-4.3.6 Undo.** Given I recorded a payment by mistake, when I (or an admin) delete it, then balances go back to what they were.

### US-4.4 See my overall balance (MVP)
As a member, I want my dashboard to show my total across all groups ("you owe $42.10, you are owed $15.00") so that I see the big picture.

**Acceptance criteria**
- **AC-4.4.1 Totals.** Given I'm owed $15.00 in one group and owe $42.10 in another, when I open my dashboard, then I see "You owe $42.10" and "You are owed $15.00" separately.
- **AC-4.4.2 Per group.** Given the totals are shown, then I can see which groups each amount comes from and click through to them.
- **AC-4.4.3 Several currencies.** Given my groups use different base currencies, then the totals are shown per currency (until US-1.4 converts them).
- **AC-4.4.4 Nothing owed.** Given all my balances are $0.00, then the dashboard says "You're all settled up".

### US-4.5 Visual debt graph (V2)
As a member, I want a diagram of who owes whom so that I can understand the group's debts quickly.

**Acceptance criteria**
- **AC-4.5.1** Given a group has unsettled balances, when I open the graph, then each person is a node and each suggested payment from US-4.2 is an arrow labelled with its amount.
- **AC-4.5.2** Given everyone is settled up, then the graph shows "Everyone is settled up" instead of arrows.

---

## Epic 5: Activity and audit log

### US-5.1 Group activity feed (V2)
As a member, I want to see a feed of changes ("Sam edited 'Dinner' from $80 to $95") so that nothing changes without me knowing.

**Acceptance criteria**
- **AC-5.1.1** Given someone creates, edits or deletes an expense or payment, then an entry is added with who did it, what changed (old and new values) and when.
- **AC-5.1.2** Given I'm a member, when I open Activity, then I see the group's entries newest first, 20 at a time.
- **AC-5.1.3** Given any user, when they try to edit or delete a log entry through the API, then no such endpoint exists (405 or 404).
- **AC-5.1.4** Given an expense was deleted, then its log entries are still visible.

---

## Epic 6: Non-functional stories (good for the README and interviews)

### US-6.1 Access control (MVP)
As a member, I want to be sure that people outside my group can't see or change its data.

**Acceptance criteria**
- **AC-6.1.1** Given I'm not a member of a group, when I request any of its data (details, expenses, balances, plan, invites) by id, then I get 404 Not Found, so I can't even tell the group exists.
- **AC-6.1.2** Given I'm a member, when I call an admin-only action (invite, remove member, edit trip dates), then I get 403 Forbidden.
- **AC-6.1.3** Given an integration test suite, then every group endpoint has a test proving AC-6.1.1.

### US-6.2 Clear errors (MVP)
As a frontend developer, I want every API error to come back in the same JSON format so that the UI can show useful messages.

**Acceptance criteria**
- **AC-6.2.1** Given any error, then the response body has `status`, `error`, `message`, `path`, `timestamp` and, for validation errors, a `fieldErrors` list of `{field, message}`.
- **AC-6.2.2** Given an unexpected server error, then the response is 500 with a generic message, and no stack trace or SQL is shown to the user (it is only logged).
- **AC-6.2.3** Given a validation error, then the React form shows each message next to its field.

**Notes:** `@RestControllerAdvice` with one handler per exception type.

### US-6.3 API documentation (MVP)
As a developer or recruiter, I want interactive API docs (Swagger UI) so that I can explore the endpoints without reading the code.

**Acceptance criteria**
- **AC-6.3.1** Given the app is running, when I open `/swagger-ui`, then every endpoint is listed, grouped by feature, with request and response examples.
- **AC-6.3.2** Given I log in through Swagger's Authorize button with a token, then I can call protected endpoints from the page.
- **AC-6.3.3** Given a new endpoint is added, then it appears in the docs without extra manual steps (springdoc-openapi).

### US-6.4 Try the demo (MVP)
As a recruiter, I want a demo login with seeded data so that I can click around in 30 seconds without signing up.

**Acceptance criteria**
- **AC-6.4.1** Given I'm on the login page, when I click "Try the demo", then I'm logged in as a demo user without typing anything.
- **AC-6.4.2** Given I'm the demo user, then I see at least one general group and one trip group with members, expenses in several categories, a payment, unsettled balances, a trip plan and a baseline, so every main screen has data.
- **AC-6.4.3** Given someone changed the demo data, when the nightly reset runs, then it is restored to the original seed.
- **AC-6.4.4** Given I'm the demo user, when I try to invite a real email address, then it is blocked, so the demo can't be used to send spam.

### US-6.5 Email delivery (MVP)
As a developer, I want emails to work locally without sending real mail, and to send real mail in production.

**Acceptance criteria**
- **AC-6.5.1** Given the app runs with the `local` profile, when an email is sent, then it appears in the Mailpit inbox and is not delivered anywhere else.
- **AC-6.5.2** Given the app runs with the `prod` profile, when an email is sent, then it is delivered through AWS SES.
- **AC-6.5.3** Given an email is sent, then it has an HTML version and a plain-text version.
- **AC-6.5.4** Given sending fails, then the error is logged and the user's request still succeeds.

**Notes:** a new SES account is in "sandbox" mode and can only send to verified addresses until you request production access.

---

## Epic 7: Trip planning and automatic baseline budget

**How the baseline works:** every planned item has an estimated cost and a *cost type* that says how it scales. The app multiplies each item out using the trip's dates and travellers, adds everything up and shows the result as the trip's **baseline** (the expected total), broken down per person and per category. Change the dates, the travellers or any item, and the baseline is recalculated.

| Cost type | Formula | Example |
|---|---|---|
| Fixed total | amount | Car rental: $300 |
| Per person | amount × people on the item | Museum tickets: $25 × 4 = $100 |
| Per night | amount × nights | Airbnb: $150 × 4 nights = $600 |
| Per person per day | amount × people × days | Food: $40 × 4 people × 5 days = $800 |

Fixed-total and per-night items are shared equally among the people on the item. Per-person and per-person-per-day items are charged in full to each person on the item.

### US-7.1 Set up a trip (MVP)
As a group admin, I want to give a trip group a destination, start date and end date so that the plan and the budget are based on the real length of the trip.

**Acceptance criteria**
- **AC-7.1.1 Save.** Given I'm the admin of a trip group, when I enter a destination, a start date and an end date, then they are saved and shown at the top of the Plan tab (200).
- **AC-7.1.2 Days and nights.** Given the trip runs May 10 to May 14, then it shows 5 days and 4 nights. Given it starts and ends on the same day, then it shows 1 day and 0 nights.
- **AC-7.1.3 Date order.** Given the end date is before the start date, when I save, then it fails (400).
- **AC-7.1.4 Maximum length.** Given the trip is longer than 90 days, when I save, then it fails (400).
- **AC-7.1.5 Travellers.** Given the group has 4 members, then all 4 are travellers by default, and a member who joins later becomes a traveller too.
- **AC-7.1.6 Admins only.** Given I'm not an admin, when I try to change the dates, then it is rejected (403).

### US-7.2 Add planned items (MVP)
As a trip planner, I want to add what we plan to spend on (the hotel, flights, tours, a food allowance) with an estimated cost so that the baseline builds itself.

**Acceptance criteria**
- **AC-7.2.1 Add.** Given I'm a member of a trip group, when I add an item with a name, category, estimated amount and cost type, then it appears in the plan with status Planned (201).
- **AC-7.2.2 Optional fields.** Given I'm adding an item, then I can also set a date (within the trip) and a booking link (a valid URL).
- **AC-7.2.3 Who it applies to.** Given I don't choose people, then the item applies to all travellers. Given I choose 2 of the 4, then it applies only to them.
- **AC-7.2.4 Validation.** Given the amount is zero or negative, the name is blank, the cost type or category isn't on the list, the date is outside the trip, or no traveller is selected, then saving fails with field errors (400).
- **AC-7.2.5 Edit and delete.** Given an item is Planned, when I edit or delete it, then the baseline updates. Given an item is Booked, when I try to delete it, then I'm told to delete its expense first (409).

### US-7.3 See the baseline automatically (MVP)
As a member, I want to see the trip's total expected cost, my own share, and the total per category, without doing any maths myself.

**Acceptance criteria**
- **AC-7.3.1 Worked example.** Given 4 travellers on a 5-day / 4-night trip, with Airbnb $150 per night, flights $350 per person, food $40 per person per day, and diving $90 per person for 2 of the 4, then the baseline is $2,980.00, each diver's share is $790.00, and each of the others' is $700.00.
- **AC-7.3.2 Per category.** Given the example above, then the categories show Accommodation $600.00, Transport $1,400.00, Food & drink $800.00 and Activities $180.00.
- **AC-7.3.3 Recalculated.** Given the example above, when the trip is extended from May 10–14 to May 10–15 (6 days, 5 nights), then the Airbnb line becomes $750.00, the food line $960.00 and the baseline $3,290.00, with no manual step.
- **AC-7.3.4 Traveller added.** Given a 5th member joins, then every item that applies to all travellers is recalculated for 5 people.
- **AC-7.3.5 Shares add up.** Given any plan, then the sum of everyone's shares equals the baseline exactly (leftover cents as in AC-3.1.2).
- **AC-7.3.6 Not editable.** Given the baseline is shown, then there is no field or endpoint to type a baseline in directly.
- **AC-7.3.7 Empty plan.** Given there are no planned items, then the baseline is $0.00 and the page suggests adding the first item.

### US-7.4 Add a safety buffer (MVP)
As a trip planner, I want to add a buffer percentage (for example 10%) so that the budget allows for surprises.

**Acceptance criteria**
- **AC-7.4.1 Buffer.** Given a baseline of $2,980.00, when I set the buffer to 10%, then a Buffer line shows $298.00 and the total budget shows $3,278.00. The baseline itself stays $2,980.00.
- **AC-7.4.2 Range.** Given I enter a buffer below 0% or above 50%, or with more than 1 decimal place, then it fails (400).
- **AC-7.4.3 Default.** Given a new trip, then the buffer is 0% and no Buffer line is shown.
- **AC-7.4.4 Per person.** Given a buffer is set, then each person's share of it is proportional to their share of the baseline.

### US-7.5 Turn a planned item into a real expense (MVP)
As a member, when I actually pay for something we planned, I want to tap "I paid for this" so that the expense form is pre-filled and the plan knows it's been booked.

**Acceptance criteria**
- **AC-7.5.1 Pre-filled form.** Given a Planned item "Airbnb, $600.00, Accommodation, all 4 travellers", when I click "I paid for this", then the expense form opens with that description, amount, category and participants, and me as payer.
- **AC-7.5.2 Real amount.** Given the pre-filled form, when I change the amount to $640.00 and save, then the expense is $640.00 and the planned item's estimate stays $600.00.
- **AC-7.5.3 Booked.** Given the expense was saved, then the item shows Booked with a link to the expense.
- **AC-7.5.4 Back to Planned.** Given an item is Booked, when its expense is deleted, then the item goes back to Planned.
- **AC-7.5.5 One expense per item.** Given an item is already Booked, then the "I paid for this" button is hidden, and the API rejects a second link (409).
- **AC-7.5.6 Cancel.** Given I open the pre-filled form, when I close it without saving, then the item stays Planned.

### US-7.6 Compare budget with actual spending (MVP)
As a member, I want to see what we planned to spend next to what we've actually spent, by category and per person, so that we know if we're over budget.

**Acceptance criteria**
- **AC-7.6.1 By category.** Given Accommodation is planned at $600.00 and $640.00 has been spent, then it shows Planned $600.00, Spent $640.00, Difference −$40.00 in red.
- **AC-7.6.2 Under budget.** Given Food & drink is planned at $800.00 and $310.00 has been spent, then it shows Difference +$490.00 in green.
- **AC-7.6.3 Unplanned spending.** Given a $25.00 taxi with category Transport and no planned item, then it is included in Transport's Spent amount.
- **AC-7.6.4 Category with no plan.** Given $60.00 was spent on Shopping and nothing was planned there, then Shopping shows Planned $0.00, Spent $60.00, Difference −$60.00.
- **AC-7.6.5 Totals.** Given the table, then a Total row compares the total budget (baseline + buffer) with total spent.
- **AC-7.6.6 Per person.** Given I open the "By person" view, then each traveller sees their planned share next to the sum of their shares of the trip's expenses.
- **AC-7.6.7 Expenses only.** Given payments between members (US-4.3), then they don't count as spending.

### US-7.7 Lock the baseline when the trip starts (V2)
As a member, I want the original plan saved when the trip begins so that we can compare the final spending with what we first expected, even if the plan was edited later.

**Acceptance criteria**
- **AC-7.7.1** Given the start date arrives, when the daily job runs, then a snapshot of the baseline, per category and per person, is saved.
- **AC-7.7.2** Given an admin clicks Lock budget before the start date, then the snapshot is taken then, and the daily job doesn't take another.
- **AC-7.7.3** Given a snapshot exists and the plan is edited afterwards, then the compare view can show the original and the current baseline side by side.
- **AC-7.7.4** Given the job runs twice on the same day, then only one snapshot exists.

### US-7.8 Budget alerts (V2)
As a member, I want an email when a category reaches 80% and 100% of its planned amount so that we can adjust before it's too late.

**Acceptance criteria**
- **AC-7.8.1** Given Food & drink is planned at $800.00, when an expense brings spending to $640.00 or more, then every traveller gets one "80% of your Food & drink budget used" email.
- **AC-7.8.2** Given spending reaches $800.00 or more, then they get one "100%" email.
- **AC-7.8.3** Given an alert was already sent for a category and threshold, then it is not sent again, even if more expenses are added.
- **AC-7.8.4** Given an expense is deleted and spending drops below a threshold, then that alert can be sent again if the threshold is crossed later.

### US-7.9 Travellers who join for part of the trip (V2)
As a trip planner, I want to set which days each traveller is there so that someone arriving on day 3 isn't charged for the first two days of food.

**Acceptance criteria**
- **AC-7.9.1** Given a 5-day trip and Maya arrives on day 3, when I set her days to 3–5, then her food line is $40 × 3 days = $120.00.
- **AC-7.9.2** Given per-night items, then Maya's share counts only the nights she is there, and the others' shares cover the rest.
- **AC-7.9.3** Given I set days outside the trip, then it fails (400).

### US-7.10 Suggested daily costs (V2)
As a trip planner, I want suggested daily amounts for food and local transport at my destination so that I can build a plan even if I don't know the prices.

**Acceptance criteria**
- **AC-7.10.1** Given my destination has data, when I add a Food & drink item with type per person per day, then a suggested amount is shown with its source, and I can accept or change it.
- **AC-7.10.2** Given the destination has no data, then no suggestion is shown and I can still enter my own amount.
- **AC-7.10.3** Given the data source is down, then the plan still works and uses the last cached values, if any.

### US-7.11 Plan in another currency (V2)
As a trip planner, I want to enter estimates in the local currency, converted to the group's base currency.

**Acceptance criteria**
- **AC-7.11.1** Given the base currency is CAD, when I add a planned item of €150.00 per night, then it shows both amounts and the baseline uses the converted CAD amount at today's rate.
- **AC-7.11.2** Given the exchange rate changes, then the baseline is updated with the new rate until the budget is locked (US-7.7), after which the snapshot keeps the old values.

**Technical notes for Epic 7 (interview talking points)**
- Each cost type is its own class behind one `CostCalculator` interface (Strategy pattern). Adding a new type means adding one class, not editing a big `switch`.
- The baseline is calculated by a pure function (items + dates + travellers in, totals out), which makes it easy to cover with unit tests, including AC-7.3.1 to AC-7.3.5.
- Calculating on read is enough for the MVP. If it gets slow, cache the result and clear the cache when the trip changes.

---

## MVP scope at a glance
1.1, 1.2, 1.3 · 2.1, 2.2a–2.2c, 2.3, 2.4 · 3.1–3.6, 3.9 · 4.1–4.4 · 6.1–6.5 · 7.1–7.6

## Next steps
1. Agree on the MVP list
2. Design the database schema from these stories
3. Define the REST endpoints for each story
4. Set up the Spring Boot project skeleton
