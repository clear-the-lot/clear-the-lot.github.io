# The corrections form

For city staff who have no GitHub account. Google Forms is the suggestion: it is free, needs no sign-in to answer, and keeps answers in
your own account. Any form service works, since the site only needs its link.

## Settings that matter

- Publish it with Responders set to **Anyone with the link**.
- Collect email addresses: **Do not collect**. "Verified" forces people to sign in.
- **Limit to 1 response** and **Allow response editing**: off. No file upload question. All three force a sign-in.
- Test it in a private window before putting its link in `site/settings.js`.

([Google's guide](https://support.google.com/docs/answer/2839588), checked 2026-12-31.)

## What to paste

**Title:** Clear the Lot: send a correction

**Description:** Clear the Lot is an independent project. It is not affiliated with any city, the county or the state. Use this form if a figure or a
note looks wrong. We post the correction and what we changed on a public page, never your name, email or job. Please leave out
street addresses, parcel numbers, permit numbers and anything about an applicant or resident.

| # | Question | Type | Required |
|---|---|---|---|
| 1 | Which city? | Dropdown: the 34 areas on the site | Yes |
| 2 | What looks wrong? | Dropdown: Application wait, Issued wait, Finalized wait, Homes permitted, Backyard-unit permits on file, A note about how the city records things, A downloaded file, Something else | Yes |
| 3 | What does the site say now? | Short answer | Yes |
| 4 | What should it say, and how do you know? A public link or report name helps. | Paragraph | Yes |
| 5 | Do you work for this city? | Choice: Yes, No, Prefer not to say | No |
| 6 | May we write to you with a question? If so, your work email. Only the site's author sees it. | Short answer | No |

## When one arrives

1. Check it against the records. A correction is a lead, not a fact.
2. Open a GitHub issue yourself with the city, the figure, what was wrong and the public source. Leave out the sender's name, email and job title, and do
   not write "a city employee told us": in a small city that can identify someone.
3. Fix it in the next update, or sooner if it misleads, and close the issue with what changed.
4. Delete the sender's email from the form once it is settled.
