# Changelog

What changes in each version. Versions follow [semantic versioning](https://semver.org): while they start with 0, a new version can ask you to change `event.yaml`, and this file will say how.

## Unreleased

- **New staff panel.** An overview shows the countdown, how many teams reached each step, what needs attention and how the scores are spread. It refreshes by itself every 30 seconds.
- **New scoring screen for the jury.** Each criterion is as wide as its weight, so the filled area is the total. It works with the keyboard and keeps unsaved scores if you close it by accident.
- **New schedule on the home page.** It is now a route: past stops are checked and the mascot waits at the next one.
- **The mascot welcomes the staff.** On the sign-in page it leans in to read the email and hides while a password is typed. After signing in it runs across the screen and opens the panel. People who prefer less motion go straight in.
- **Coding agents start by asking.** If `event.yaml` is still the example, they ask the organizer what they need before touching anything.
- **Dark mode** on the whole website. It follows the device, and a button changes it.
- **Easier invitations.** The email has a button that signs people in without copying the temporary password. Passwords now have only letters and digits, because some email apps copied them cut at the first symbol.
- **Forgotten passwords** can be changed from the sign-in page.

To update an event that is already deployed, run `./kirothon deploy`.

## 0.1.0

The first public version.

- **Website** in English and Spanish, with registration, submissions, schedule, rubric and results. All of it comes from `event.yaml`.
- **Staff panel** with three roles: admin, jury and staff.
- **AI reviewer** that runs on AWS or on your computer, with Bedrock, the Anthropic API, a service that speaks the OpenAI format, or Kiro CLI.
- **One command** to check, try, deploy and delete an event: `./kirothon`.
- **Terraform** for the whole infrastructure, in your own AWS account.

Still untested: signing in to the staff panel on AWS, real reviews with the Anthropic API and Kiro CLI, and the default model (we used Sonnet 4.6).
