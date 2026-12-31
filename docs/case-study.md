# Case study: Kirothon Univalle 2026

[See the page of the event](https://awsunivalle.dev/kirothon) (in Spanish).

[Leer en español](case-study.es.md)

On Saturday, December 19, 2026, the AWS Student Builder Group at Universidad del Valle in Tuluá, Colombia, held what its organizers describe as the first Kirothon in the country, with support from Kiro. Teams of one to three people had one afternoon, from 2 to 7 p.m., to build anything they wanted with Kiro. Some were in the room and some were online.

The group built its own platform for that day. Kirothon Kit is that platform rewritten so that another community can use it.

## The numbers

![27 teams signed up, 13 submitted a project, 5 went to the final and 3 won a place on the podium](images/teams-en.png)

| | |
| --- | --- |
| People registered | 80: 52 in person and 28 online |
| People still online after an hour | 22 |
| Projects reviewed by the AI | 13 of 13 |
| Reports it wrote | 26, because 8 teams improved their project and submitted again |
| Judges in the final | 3 |
| Winning score | 83 out of 100 |
| Prizes | 4,000 Kiro credits, shared by 11 people |

The numbers come from the platform's records and the call's attendance log, and from the organizers for registrations and prizes.

## What people built

- **Donated lunches.** Students donate campus lunches, and others claim them with a QR code.
- **Cloud Royale.** A 3D battle royale in the browser that teaches cloud concepts.
- **Tachón.** It hides sensitive data in documents before you share them.
- **Guardian.** An agent on Amazon Bedrock AgentCore that watches the security and cost of an AWS account. It won both special mentions, Best Use of Kiro and Best Pitch.

## How the platform behaved

**Every project got a report.** A typical review took between 2 and 4.5 minutes. One failed because the repo took more than 90 seconds to download, and it was reviewed later.

**Teams used the report to improve.** Eight of the 13 submitted again, one of them six times. Three teams went from 26 to 67, from 17 to 59 and from 51 to 61, out of the 85 points that the AI could give. The other 15 belonged to the pitch.

**The AI narrowed the field, and people chose the winners.** After the last submissions, seven teams were between 61 and 67 points. That is too close to call from a repo, so three judges watched the five finalists and scored them.

## What we changed because of it

| What happened | What Kirothon Kit does |
| --- | --- |
| Reviews ran on an organizer's computer, which had to stay on | They run on AWS by default. Your own computer is still an option |
| A schedule that should have started reviews every 5 minutes fired twice all afternoon | Each submission starts its own review |
| The top scores were almost tied | Only the jury's scores decide the final ranking |
| Rubric, dates and texts were spread through the code | They are in `event.yaml` and `locales/` |

## What we did not measure

We did not compare the AI's scores with those of a person who read every repo, so we cannot say how accurate it was. We also did not survey the teams.
