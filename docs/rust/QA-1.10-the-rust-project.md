# 1.10 The Rust Project: Teams, RFCs, Annual Project Goals, Code of Conduct

The engineer who has been waiting for `try` blocks since [section 1.7](QA-1.7-the-release-train.md) comes back with a plan. The team uses Rust at work now, the feature matters to the parser's error handling, and surely the Rust people would stabilize it sooner if they heard from real users. So: who is "the Rust people"? Where does one send a request? Is there a company that owns the language, a committee, a mailing list, a vote?

None of those, exactly. Rust is built by a large group of mostly volunteer contributors organized into teams, with written procedures for how decisions are made. The procedures are public, and a good portion of the answer to "when will `try` blocks land" is written down in them. This section walks through the structure from the bottom up: what the teams are, how a decision gets made, how the project decides what to work on in a given year, and the code of conduct that governs how all of it is conducted. It ends by returning to the `try` blocks question with the tools to answer it.

## 1.10.1 Who the Project is made of

The Rust Project is the collection of people who build the language, the compiler, the standard library, Cargo and the surrounding tooling. The official governance page describes it as composed of many teams, developed by many contributors, and lists the top-level teams: the Leadership council, and the compiler, dev tools, infrastructure, language, library and moderation teams, plus a team called the launching pad, which the page describes as an interim home for teams.

The names map onto things you have already met. The **language team** designs and helps implement new language features, so it is the team behind the `T-lang` label on the `try_blocks` tracking issue in section 1.6. The **library team** manages the standard library and the official `rust-lang` crates. The **compiler team** develops and manages compiler internals and optimizations. The **dev tools team** covers the tooling around the language, and the **infrastructure team** manages what the Project itself runs on, including CI (the automated builds and tests), releases, bots and metrics. The **moderation team** helps uphold the code of conduct and mediates conflicts between team members. And the **Leadership council**, which the governance page describes as charged with the success of the Project as a whole, consists of representatives from the top-level teams.

Beneath the top level there are many more teams. The Project publishes its team data through an API, and on the day I wrote this section it listed 172 entries: 80 of kind `team`, 48 of kind `marker_team`, 31 of kind `working_group` and 13 of kind `project_group`. The `marker_team` kind appears to be bookkeeping; the very first entry in the data is one named `all`. The same data shows how the structure nests. The Cargo team is a subteam of dev tools, the types team is a subteam of compiler, the release team is a subteam of infrastructure, and the language documentation team is a subteam of the language team. When a pull request or issue carries a label such as `T-lang` or `T-libs`, the prefix `T-` names the team that is responsible for triaging it.

The structure is not frozen, and the Project says so. The RFC that created the Leadership Council listed an initial set of top-level teams that included Crates.io and Release as top-level teams, and said outright that "this list is not an optimal set of top-level teams," asking the Council to review it. Today's governance page does not list those two as top-level, and the data shows them under dev tools and infrastructure. The same RFC calls the council the successor of the earlier "core team." Governance in Rust is itself developed through the same RFC process, which is the next thing to understand.

## 1.10.2 How a decision gets made: the RFC process

The governance page opens with one sentence about decisions: each major decision in Rust starts as a Request for Comments, an **RFC**. An RFC is a written proposal, submitted as a document to a public repository, that everyone is invited to discuss. [Section 1.7](QA-1.7-the-release-train.md) met one, number 2497 for `let` chains, from the receiving end. Here is the process from the author's side, as the RFC repository documents it.

**When you need one.** The process applies to "substantial" changes to Rust, Cargo, Crates.io or the RFC process itself. The repository's examples of what counts include any semantic or syntactic change to the language that is not a bug fix, removing language features including feature-gated ones, and large additions to the standard library. Some changes do not need one: rephrasing or reorganizing without changing meaning, improvements that strictly improve objective measures such as removing a warning or a speedup, and additions only noticed by developers of Rust itself. Minor additions to the standard library need only an **ACP**, short for API Change Proposal, which the standard library developer guide describes as a lightweight first step in which the library API team reviews the proposed change. The repository warns that a pull request implementing a new feature without an RFC may be closed with a polite request to write one first.

**The path.** The author forks the RFC repository, copies a template, fills it in, and submits a pull request. The pull request number becomes the RFC's number, which is why numbers such as 2497 and 3614 are really pull request numbers. The pull request is labeled with the most relevant subteam, which triages it and assigns a member. Discussion happens in the pull request, and authors are expected to revise in response; the repository asks them to make changes as new commits and not to squash or rebase visible history, so that readers can follow what changed. The repository is also blunt about quality: RFCs that do not present convincing motivation, that show a lack of understanding of the design's impact, or that are disingenuous about the drawbacks or alternatives "tend to be poorly-received."

**The decision.** At some point a member of the subteam proposes a motion for **final comment period**, abbreviated FCP, with a stated disposition: merge, close or postpone. The repository specifies that this does not require consensus among all participants in the thread, which it calls usually impossible, but it does require that the argument for the disposition has been clearly articulated and that there is no strong consensus against it outside the subteam. All subteam members must sign off before the period begins, and the repository says this is often the point at which many members first review the RFC in full depth. The period lasts ten calendar days, so that it is open for at least five business days, and it is advertised widely, for example in the weekly newsletter This Week in Rust. In most cases nothing new is raised and the RFC is merged or closed. If a substantial new argument arrives, the period is canceled and the RFC returns to development.

**What "accepted" does and does not mean.** A merged RFC becomes "active," which the repository describes carefully. It means that in principle all the major stakeholders have agreed to the feature and are amenable to merging it. It does not mean the feature will necessarily ship, and it says nothing about the priority of implementation or whether anyone is assigned to build it. The repository adds that, while the author need not write the implementation, it is by far the most effective way to see an RFC through, and that authors should not expect other project developers to take responsibility for their accepted feature.

That last point is exactly the situation of `try` blocks. The tracking issue's `B-RFC-approved` label means the decision stage is complete. What remains is implementation, testing and the stabilization process from section 1.7. Approval is not a queue position.

## 1.10.3 How the Project decides what to work on: annual goals

An RFC answers "should this change be made." It does not answer "who is going to do it this year." A volunteer project cannot assign work the way a company does, so Rust uses a second process, the **Project Goals** program, which began as an experiment in the second half of 2024 under RFC 3614. That RFC's stated motivations include focusing effort and avoiding burnout, noting that a common contributor to burnout is a sense of lack of agency, of debates without resolution, and of unclear priorities. It also aimed to help would-be contributors learn what help is wanted, and to help the Rust Foundation and the Project communicate, since programs like fellowships and grants had struggled to identify what kind of work to fund.

The current round is described in RFC 3935, started on 2026-02-23. It established the 2026 slate of 92 goals along with roadmaps, which describe multi-year development arcs. Its text says that, in comparison to prior rounds, the Project "changed to annual goals rather than six-month goal periods," to give more time to discuss and organize.

The RFC explains how the process differs from a company's. In a company, leadership sets goals and assigns employees. Rust has contributors who volunteer, so goals begin with the contributor, the person or company that wants to do the work. Contributors propose goals and Rust teams accept them. When a team accepts a goal, a team member becomes its **champion**, who mentors the contributor, helps them navigate the Project and makes sure the work gets review attention. The RFC puts the exchange in one sentence: the contributor commits to doing the work, and the Project commits to supporting it. It describes goals as the Project's "front door" for contributors, and as a roadmap for users, who get an early picture of the work expected that year.

You can follow a goal. Each one has a tracking issue where contributors and champions are expected to post regular updates, which are also posted to the Project's chat in a `#goals` channel, and regular blog posts cover major developments.

This gives a precise answer to part of the `try` blocks question, as of the day I checked. I searched the 2026 list of 92 goals for "try block" and found no match. It does not mean the feature is dead. The RFC says new goals can be added during the year if their resources are already known, and a feature can progress without being a headline goal. What it does mean is that no contributor has formally committed a champion-backed goal to it for this year, which is information a team should have before planning around the feature.

## 1.10.4 The code of conduct and the moderation team

All of this, the RFC threads, the goals discussion, the chat, depends on people being able to disagree about design without driving each other out. The Project's code of conduct is the written standard for that.

It commits to "a friendly, safe and welcoming environment for all, regardless of level of experience, gender identity and expression, sexual orientation, disability, personal appearance, body size, race, ethnicity, caste, age, religion, nationality, or other similar characteristic." Several of its norms bear directly on technical discussion. It asks people to be kind and courteous, and to respect that people have differences of opinion and that every design or implementation choice carries a trade-off and numerous costs, adding that there is seldom a right answer. It asks that unstructured critique be kept to a minimum, with the suggestion to make a fork and see how an idea works. It says people will be excluded from interaction if they insult, demean or harass anyone, and it names spamming, trolling, flaming and baiting as unwelcome.

Enforcement is in the hands of the moderation team, the one listed with the top-level teams above. The code says moderators respond to violations first with a warning, then with removal from the channel, and, if the behavior continues, with a ban. Complaints about a ban are to be taken to a moderator in private, not in the channel. The code holds moderators to a higher standard than other community members. For a contributor, the practical reading is that the same norms apply to a pull request comment, a tracking-issue reply and a forum post, and that a new user asking why a feature is not stable yet is welcome, while demanding it is not.

## 1.10.5 The Project and the Foundation

One more distinction prevents a common confusion. The Rust Foundation is a separate organization from the Project. The Rust Book's foreword, written by the Foundation's executive director, says the Project is robustly supported by the Foundation, which invests in initiatives to ensure Rust is secure, stable and sustainable. The Leadership Council RFC describes how the two connect: the Council is responsible for establishing the process for selecting **Project directors**, who are the mechanism by which the Project's interests are reflected on the Foundation's board. In short, the Foundation supports the Project, through programs such as the fellowships and grants that RFC 3614 mentions, and the Project's teams make the technical decisions. The goals RFC from section 1.10.3 lists helping the two communicate as one of its aims.

## 1.10.6 Back to the question: what can the team do about `try` blocks?

With the structure in hand, the engineer's options are concrete, and none of them is "email the Rust people."

First, read the tracking issue, which is where the language team and users discuss the feature's state and outstanding questions. Second, use the feature on nightly in a real code path, and report what works and what hurts, constructively and with a small reproducing example, as the code of conduct and the stabilization process both value concrete experience. Third, if the team has capacity, consider the goals process: contributors propose goals, a team champion mentors them, and the program describes itself as the front door. That is the route by which a company's engineers turn an itch into scheduled work, and the 2026 round, as of today, has no `try` blocks goal. Fourth, plan around uncertainty, as section 1.7 advised: write the parser's error handling with `?` and helper functions on stable, and revisit when a stabilization pull request appears.

## 1.10.7 Try it yourself

1. A colleague proposes adding a new syntax for declaring constants. Which process does it go through, and what are the stages from proposal to a decision?
2. Another colleague wants a small convenience method added to `Option` in the standard library. Does it need an RFC?
3. A tracking issue carries the labels `B-RFC-approved` and `T-lang`, and a teammate says "approved means it ships next release." Explain what is wrong with this.
4. Fetch the Project's team data and count the entries by kind. How do your numbers compare with the ones in section 1.10.1?

```python
import json, urllib.request
from collections import Counter

url = "https://team-api.infra.rust-lang.org/v1/teams.json"
teams = json.load(urllib.request.urlopen(url))
print(len(teams), Counter(t["kind"] for t in teams.values()))
```

**Solutions.**

1. It is a semantic or syntactic change to the language, so it needs an RFC. The author submits a pull request to the RFC repository, the pull request is labeled with the language team, which triages it and assigns a member, and the discussion refines the design. A member of the team then proposes final comment period with a disposition (merge, close or postpone), all team members sign off, and a ten-day period lets stakeholders object. If nothing new arises, the RFC is merged and becomes active, which still only means the design is agreed in principle.
2. Usually not. The RFC repository says minor additions to `std` need only an ACP, a lighter proposal to the library team. Larger additions to the standard library do need an RFC, so the size of the change decides.
3. Approval is a statement about the design, not about scheduling. An active RFC says the major stakeholders agree in principle. It implies nothing about implementation priority or whether anyone is assigned to build it. After that, the feature still needs an implementation, the testing period on nightly, and the stabilization steps of section 1.7, and only a merged stabilization pull request puts it on the train.
4. On 2026-12-11 the total was 172, with 80 of kind `team`, 48 `marker_team`, 31 `working_group` and 13 `project_group`. Your numbers will probably differ, since teams are created, merged and archived as the Project's structure evolves, which is the point of the section on how the structure changes.

## Closing thought

Rust has no owner who can be asked for a favor. It has written procedures that anyone can read and use, from an RFC that argues a design to a goal that commits a contributor and a team to each other. A feature's progress is best understood by reading those documents, and the best way to move it is to follow them.

## Sources

- [Rust governance](https://www.rust-lang.org/governance): the RFC process statement, the list of top-level teams and their charges, and the Rust Forge pointer for contributors.
- [rust-lang/rfcs, README](https://github.com/rust-lang/rfcs): when an RFC is needed, what does not need one, ACPs, the pull-request process, final comment period, and what an active RFC means.
- [RFC 3392: Leadership Council](https://rust-lang.github.io/rfcs/3392-leadership-council.html): the Council as successor of the core team, the initial top-level teams and the statement that the list is not optimal, and the relationship to the Rust Foundation through Project directors.
- [Rust Project Goals](https://goals.rust-lang.org/) and [the 2026 goals](https://goals.rust-lang.org/2026/index.html): the annual 2026 slate of 92 goals under RFC 3935, champions, tracking issues and how goals are proposed and accepted.
- [RFC 3614: Project goals](https://rust-lang.github.io/rfcs/3614-project-goals.html): the original experimental goals program and its motivations.
- [Rust code of conduct](https://www.rust-lang.org/policies/code-of-conduct): the conduct standards and the moderation policy.
- [Rust team data API](https://team-api.infra.rust-lang.org/v1/teams.json): the team structure and kinds counted in section 1.10.1.
- [The Rust Programming Language, Foreword](https://doc.rust-lang.org/book/foreword.html): the Rust Foundation's support of the Project.
- [Standard Library Developer Guide, API Change Proposals](https://std-dev-guide.rust-lang.org/feature-lifecycle/api-change-proposals.html): the ACP as a lightweight first step for new standard library APIs, reviewed by the library API team.

The `try` blocks engineer and the team are a hypothetical scenario written for this section. The team counts come from the Project's data API as read on 2026-12-11 and change over time, and the Python snippet in the exercises was run as written and printed the counts quoted. The search of the 2026 goals page for "try block" was a text search of the page as fetched on the verification date. The page does not name any individual contributors or team members.

Verified on: 2026-12-11
