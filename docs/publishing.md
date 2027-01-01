# Publishing for the first time

The owner approved going public on January 1, 2027.

Steps 1 and 2 were done on January 1, 2027. Steps marked **you** need your own account. Step 3 makes the code public, and publishing cannot be fully taken back.

1. **You: make the organization.** Signed in to GitHub, open <https://github.com/account/organizations/new?plan=free>. Name it
   `clear-the-lot` (it looked free when checked, but that is not a guarantee), use your own email as the contact, and choose that it belongs to your
   personal account. Skip inviting people. If the name is taken, pick another: the address follows it.
2. **You: make the two accounts, and fill in `site/settings.js`.**
   - Visitor counts: sign up at <https://www.goatcounter.com/signup>. The code you choose is the `goatcounter` setting. Read its terms first;
     it is free for reasonable public use. In its settings, block your own visits.
   - Corrections: make the form in [corrections-form.md](corrections-form.md). Its public link is `correctionsForm`.
   - `issues` is `https://github.com/clear-the-lot/clear-the-lot.github.io/issues`.
   - Check that `creditName` is how you want to be named.
3. **Make the repository**, public, named exactly `clear-the-lot.github.io`, with no README. Free accounts need a public repository for Pages.
   Add a label named `correction`. Before the first push, in Settings, Pages, set Source to **GitHub Actions**.
4. **Push `main`.** The Publish workflow checks everything, then puts the site at <https://clear-the-lot.github.io>.
5. **Protect `main`.** In Settings, Rules, require a pull request and the `check` job before merging.
6. **Look at the live site** on a phone and a computer. Save one file of each kind, open the form while signed out, and check that
   GoatCounter shows the visit.

GitHub's own guides: [making a Pages site](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site) and
[choosing GitHub Actions as the source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) (checked 2026-12-31).
