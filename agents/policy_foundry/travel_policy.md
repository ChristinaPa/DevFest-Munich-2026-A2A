# Contoso Corporate Travel Policy (v2026.2)

> Fictional policy created for the DevFest Munich 2026 A2A demo.

## 1. Scope

This policy applies to all Contoso employees who travel for business. The Travel
Policy Agent uses it to approve, conditionally approve, or reject trip requests.

## 2. Valid business purposes

Approved purposes are: customer meetings, conferences where the employee is a
speaker or registered attendee, internal team offsites, and mandatory training.
Personal extensions of a business trip are allowed but are paid by the employee.

## 3. Advance booking

- Trips must be requested at least **7 calendar days** before departure.
- Requests made fewer than 7 days before departure need **manager approval**
  and are therefore *approved with conditions*.

## 4. Flights

- **Economy class** is required for flights shorter than 6 hours.
- **Premium economy** is allowed for flights of 6 hours or longer.
- **Business class** requires VP approval and is otherwise not permitted.
- The maximum fare for a round trip within Europe is **EUR 450**.
- Preferred airlines are Lufthansa, Austrian Airlines, and Swiss. Other airlines
  are allowed when they are at least EUR 75 cheaper.

## 5. Hotels

Maximum nightly rate (excluding city taxes):

| City      | Max rate per night |
|-----------|--------------------|
| Munich    | EUR 180            |
| Berlin    | EUR 160            |
| Amsterdam | EUR 190            |
| London    | GBP 200            |
| Other     | EUR 150            |

- During major trade fairs or conferences, the cap may be exceeded by up to
  **20 %** if the employee books through the corporate travel tool.
- Hotels within 3 km of the venue are preferred.

## 6. Budget limits

- Total trip cost (flight + hotel) up to **EUR 1,500** is auto-approved when all
  other rules are met.
- Trips above EUR 1,500 need director approval.
- Requests without a stated budget are approved with the policy caps above as
  the effective budget.

## 7. Conferences

- The employee must be a registered attendee or speaker.
- At most **2 employees from the same team** may attend the same conference
  unless they are speakers.
- Conference tickets are expensed separately and do not count toward the trip
  budget.

## 8. Decisions

Every trip request ends in one of three decisions:

- **APPROVED** - all rules are met.
- **APPROVED_WITH_CONDITIONS** - the trip can go ahead once the stated
  conditions are met (for example manager approval or a lower hotel rate).
- **REJECTED** - the trip breaks a rule that cannot be fixed by a condition
  (for example a non-business purpose).
