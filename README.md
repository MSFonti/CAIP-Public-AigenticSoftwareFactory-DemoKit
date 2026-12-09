<!-- The AI-Driven Software Factory on Microsoft · Starter Kit · Status: illustrative samples – verify against current documentation (checked 2026-12-09). Provided as is, without warranty. -->
# Starter Kit – The AI-Driven Software Factory on Microsoft

<img src="assets/daedalusforge-logo.png" alt="Logo of the fictional company DaedalusForge" width="120">

Companion repository of the blog series [The AI-Driven Software Factory on Microsoft](https://blog.itworksmart.ch/ai-software-factory-01-ip-protection) on blog.itworksmart.ch. One folder per blog part. Every folder holds complete sample files (policies, workflows, templates, scripts and queries) and a README that explains prerequisites, how to use the files, how to verify them and where they belong in your own `factory-baseline` repository. The running example is the fictional company DaedalusForge AG; all organisation names, people, IDs and values are fictional.

| Part | Folder | Topic | Files | What is inside |
|---|---|---|---|---|
| 1 | [part-01-ip-protection](./part-01-ip-protection/) | From IP to Deployment | 14 | IP register from repository properties, crown-jewel ruleset, same-day offboarding check for leavers and suppliers, exfiltration detection, shipping-form decision record |
| 2 | [part-02-agentic-spec-driven](./part-02-agentic-spec-driven/) | Agents and Spec-Driven Architecture | 14 | Constitution, spec/plan/tasks templates, example spec with acceptance-criterion IDs, agent instructions, acceptance-criterion coverage check, ruleset for the protected branch |
| 3 | [part-03-three-tiers](./part-03-three-tiers/) | Three Tiers | 14 | Split-decision helper, application passport schema and example, transfer manifest, exit and entry gates for the two-key transfer, management groups, cross-profile identity policy, admission control |
| 4 | [part-04-ai-integration-operations](./part-04-ai-integration-operations/) | AI in Integration and Operations | 15 | Operational envelope for the SRE agent, narrow custom role, deny policies, budget, pre-tool-call envelope check, trust-level rules, AI evaluation and red-teaming scripts, demotion rule, operability contract |
| 5 | [part-05-technology-blueprint](./part-05-technology-blueprint/) | Technology Blueprint on the Microsoft Cloud | 14 | factory-baseline layout, management groups and policies (Bicep), GitHub settings (Terraform), secretless OIDC deployment, build-attest-sign workflow, AI gateway policy, Conditional Access, day-1 settings, drift detection |
| 6 | [part-06-hybrid-sovereign](./part-06-hybrid-sovereign/) | Hybrid and Sovereign | 14 | Hosting-profile decision, bundle manifest, bundle build and offline verification scripts, Notation trust policy, revocation list, two-person import runbook, Foundry Local sample, disconnected readiness checklist |
| 7 | [part-07-federated](./part-07-federated/) | Federated Software Factory | 14 | Relationship contracts with schema (Fabrikam, Atlantis), federation register, partner attestation check, Azure Lighthouse delegation, customer policies as pull-request checks, supplier intake, notification clock |
| 8 | [part-08-operating-model](./part-08-operating-model/) | Introducing the Factory | 14 | Operating model as code, metric catalogue with counter-metrics, baseline collector, phase-exit criteria, roadmap, cadences, autonomy-promotion template, system metrics query, business-case worksheet |

## How to use

1. Read the part's main article and deep dive first; each kit file is explained there as a practical example.
2. Copy only what you need into your own repository, replace every `<placeholder>` and the fictional DaedalusForge values.
3. Run the verification step in the part's README before you enforce anything.
4. Keep the guideline IDs in the file headers, so evidence and reviews can refer to them.

## Disclaimer

Illustrative samples, provided as is, without warranty. Product names, API versions, parameters and statuses were checked on 9 December 2026 against official documentation where possible; open items are listed in the editorial notes of each deep dive. This is the personal work of the author, not an official Microsoft publication. Dates in the sample files are illustrative values around the status date; the DaedalusForge story counts in programme months (M0 = programme start).
