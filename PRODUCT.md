# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML and CSS written by hand, no framework (the owner's choice). Site copy in Spanish and English; Spanish is written first and the structure must allow the English version.

## Users

Anyone may enter. The visitors that matter are:

- People who hire: recruiters and companies evaluating David for a position.
- People who may want to work with him as a freelancer or collaborator, persuaded by his track record and personal brand.
- Technical people who are curious about what he builds.

Many of them are not technical. They must understand who he is and that he is good within seconds, and be able to go deeper if they want.

## Product Purpose

The personal portfolio of David Gutiérrez Rodríguez (Sevilla). It shows who he is, what he has done across his career and what he is doing now. Success: the visitor thinks "este tío es bueno", sees him as a professional, and wants to see the whole site rather than read it out of obligation.

It does not sell projects to the visitor. Selling projects is the job of RAIL Consulting's own website. The portfolio may lead someone there, but it is not a lead funnel.

## Positioning

David's own model of his work: he wins time for the client. He takes decisions and builds a product (the "cómo"), which wins an amount of time (the "cuánto"), and the client sees that win through their evolution with him. A project is that whole cycle.

Each project is represented by an "ente": a mascot figure whose body takes the material of the project's world and which carries something that identifies what was built. The mascot reflects the project's progress. When there is a client it represents the client; otherwise (open source, RAIL itself) it represents the project.

Each project also takes the look of "la materia de su mundo": glass for Kurtenglass, pigments for CSIC, rails for RAIL, data for Loyola.

## Operating Context

- Projects have a state that changes over time. State is edited by hand at first, in a small data file per project. Later an assistant will read David's repositories and his local issue tracker (gutiline) daily and update that data, so he maintains nothing by hand. The site must be built so that both write the same data.
- Sections grow slowly: hackathons start with one entry and are expected to accumulate; the open-source Rust apps are released as they mature.
- The visitor explores. There are three exits, one per kind of visitor: contact and profile (hiring), RAIL Consulting (someone with a project), GitHub and the apps (technical).

## Capabilities and Constraints

Content, in order of weight:

1. Opening: David himself. Real photo, full name, what he does, and his career from 2019 (programming since age 16, self-taught) to today. It carries a discreet hint of what comes below.
2. RAIL Consulting: co-founder. Engineering consultancy in Sevilla, founded with Mario Pantoja Castro. Give it a lot of weight.
3. Client work: Kurtenglass (custom CRM/ERP) and CSIC (freelance software developer, Instituto de la Grasa). What can be told about each client is agreed with David case by case.
4. Research: Universidad Loyola (research grant).
5. Open-source apps in Rust: gutishell, gutifinder, gutimail and others, each at its real stage.
6. Hackathons: one minor entry today (Find Me, Minimalist Hack).

Constraints:

- Leave IDh out entirely.
- Find Me is a minor hackathon entry, never a featured project.
- Most GitHub repositories are private. The count (68) may be shown; names and contents of private repositories may not.
- Do not show commits, what he is doing right now, or his availability.
- gutifinder is unfinished; do not use the site as a gutifinder interface.
- Mascot designs are produced by David in a separate process. Until then, mascots are provisional and must be easy to replace.

Undecided: domain; final photo; dates and wording for RAIL and Kurtenglass (neither is on his LinkedIn); what may be told about each client.

## Brand Commitments

- First impact is professionalism. The mascots and worlds are an extra layer further in; the site must never become "a world of little figures".
- Creative and original, never funny or jokey.
- Must not look like a CV or a document. No structured cards, no typical timeline.
- Must not copy known portfolio concepts: no fake operating system or desktop, no animated storytelling, no page that talks (no chat, voice or first-person persona).
- Personality shows through decisions, not through a voice: he measures things, he states real status and limits, and he chooses what is most professional for each product and client. He is not "obsessed" with any technology or trait and does not dismiss technologies.
- Say "programo desde 2019, cuando tenía 16 años" rather than a bare "+7 años de experiencia".

## Evidence on Hand

From his LinkedIn (linkedin.com/in/davidgutierreez), read on 2026-12-08:

- Investigador, Universidad Loyola, Oct 2026 to present.
- Software Developer, CSIC, freelance, Jul 2025 to Sep 2026.
- Investigador, Loyola Behavioral Lab, Oct 2025 to Jul 2026.
- Universidad Loyola, Data & Business Analytics, Sep 2024 to present (3rd year).
- Disrup3, Bootcamp FullStack3r, Apr 2023 to Aug 2023.
- Location: Sevilla.

Local material:

- RAIL Consulting website source: `../landing-RAIL` (public repo RAIL-Consulting-ES/rail-landing). Internal SFA: Go + SvelteKit + Postgres.
- Rust apps: `../gutishell` (about 55 to 60 MB of memory against about 900 MB for Warp, as measured in its README), `../gutifinder` (search results 5 to 70 ms after a keystroke on a 1.48 million-entry home folder, per its README), `../gutimail`, `../gutiAIUSAGE` (both early).
- Hackathon: `../minimalisthackathon` (Find Me, one HTML file of 31,947 bytes).
- Photo: only a 200 px image exists locally (`../landing-RAIL/src/assets/team/david-gutierrez.jpg`). A high-resolution photo must come from David.

Not on hand, never to be fabricated: client testimonials, hours saved per client, revenue or usage figures, dates for RAIL and Kurtenglass.

## Product Principles

1. The person first, the creative device second.
2. Show the work in its real state; never round a status up.
3. Everything a non-technical visitor sees must make sense without technical vocabulary.
4. The site feeds on data that can be updated without touching the design.
5. Nothing private is exposed to make the site feel alive.
