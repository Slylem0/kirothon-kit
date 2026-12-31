# Changelog

What changes in each version. Versions follow [semantic versioning](https://semver.org): while they start with 0, a new version can ask you to change `event.yaml`, and this file will say how.

## 0.1.0

The first public version.

- **Website** in English and Spanish, with registration, submissions, schedule, rubric and results. All of it comes from `event.yaml`.
- **Staff panel** with three roles: admin, jury and staff.
- **AI reviewer** that runs on AWS or on your computer, with Bedrock, the Anthropic API, a service that speaks the OpenAI format, or Kiro CLI.
- **One command** to check, try, deploy and delete an event: `./kirothon`.
- **Terraform** for the whole infrastructure, in your own AWS account.

Still untested: signing in to the staff panel on AWS, real reviews with the Anthropic API and Kiro CLI, and the default model (we used Sonnet 4.6).
