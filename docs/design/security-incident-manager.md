# Security Incident Manager

Specified 2026-12-03 with the owner; not built. This is the plan to build from. Where it
says "decided", the owner decided it; don't reopen it. Where it says "proposed", it came
out of the design session and the owner has not confirmed it: ask before building on it.
Where it says "not known", stop and ask instead of guessing.

## What it is

A general-purpose applet that watches a home's detectors and cameras while the household is
asleep or out, and decides whether what they report is worth telling anyone about.

It collects each detection as a piece of **evidence**, links the pieces that belong together
into a **chain**, and gives the chain a **level** on the ladder Sensor Watch uses (Nominal,
Task, Warning, Error, Critical). A level that nobody clears moves up. Each level has
notifications, events and actions that the household configures.

The aim, in the owner's words, is being ready, and then being sure there is something worth
shouting about. It is not about counting triggers. Two motion detectors firing one after the
other show that something is moving and where it went. They do not show what it is, and a
pet or a robot vacuum does the same. Only a detection that names what it saw (a person on a
camera) can say that.

## What it is not

- **Not an intruder alarm, and not connected to one** (decided). It never sets off, sets or
  unsets an alarm panel. The owner will look at this again after the silent run, and leans
  towards never.
- **Not the lighting that follows movement in the evening.** Lights that come on because
  someone walked past are ordinary automation and stay where they are. This applet may
  switch lights as an action of a level; that is all.
- **Not Sensor Watch.** It uses the same five levels and the same idea of escalation, and
  it may publish a level that Sensor Watch watches. It has its own rules, because a
  detection is a moment and a sensor's reading is a standing state.

## The words

- **Input:** a Home Assistant entity that reports something: a motion detector, a camera's
  person detection, a door or gate sensor, a switch that says the house is asleep.
- **Evidence:** one report from an input, with its time, its place and its kind.
- **Chain:** the evidence that belongs to one happening, in time order.
- **Incident:** a chain, its level, and what was done about it.
- **Watching:** the state in which chains are raised. Outside it they are only logged.
- **Explained:** an incident that turned out to be someone who belongs there.
- **Acknowledged:** a person has said they have seen the incident and are dealing with it.

## Inputs

Every input is configured, never fixed in the code. For each one the household says:

- **Its kind.**
  - *Movement:* something moved. It cannot say what (a PIR detector, a beam).
  - *Person:* something was recognised as a person (a camera's person detection).
  - *Exit:* a pair of inputs, in order, that only someone leaving the building can
    trigger (a sensor inside a door, then one in the porch outside it).
  - *Authorised arrival:* someone the home knows came in (a gate opened with a code, a
    number plate that `casa_mia.check_plate` allowed).
- **Its place,** so the chain can say where and in what order.
- **Whether it counts.** A camera that looks at a public road sees people who are not on
  the property. Such a camera may be left out, or logged without raising anything
  (decided: the household chooses camera by camera).

Camera detections come from the Camera Commander's incident log
(`docs/design/commander-detections.md`, "Around then"), which already notes each UniFi
Protect detection as Home Assistant pushes it. That log is widened to take the other
inputs. There is one log of evidence, not two (decided).

An input that goes quiet or unavailable is a fault with a level of its own, as it is in
Sensor Watch (proposed). When the inputs that can recognise a person are all down, no chain
can pass Task, and the applet says so; it does not go on looking healthy.

## The states that decide whether it is watching

Three more configured entities:

- **Asleep:** the household has gone to bed.
- **Empty:** nobody is in. An intruder alarm's "set" state is one source for it (decided:
  such a state is read, never written).
- **Boundary closed:** the gates are shut.

From these:

| Asleep | Empty | Boundary | What happens |
|---|---|---|---|
| no | no | any | Not watching. Chains are logged and nothing is raised. |
| yes | no | any | Watching. |
| any | yes | closed | Watching, in daylight as well as after dark. |
| any | yes | open | A visitor is expected. Chains are logged and nothing is raised. |

The last row is decided: an empty house with the gates open means a gardener or a delivery
is due. Later (decided as a direction, not designed): each place says who may be there, so
that a delivery driver on the drive is expected and one behind the house is not.

## One of ours

A chain is explained, and raises nothing, when (decided):

- it begins with an *exit*, and the house is not empty; or
- it begins with an *authorised arrival*.

Evidence inside the building does not explain movement outside on its own: someone fetching
a glass of water must not clear a stranger in the garden. The exit pair, in order, is the
proof, because nobody leaves without crossing it (decided; it stands in for door contacts
where a home has none that Home Assistant can read).

When the house is empty, nothing that starts inside is one of ours. A chain that starts
inside an empty house is worth raising in its own right (proposed).

Once explained, an incident stays explained until it ends (proposed). The cost is that a
stranger who arrives while a member of the household is outside is covered too.

## The levels

While watching (decided):

| Level | The chain holds | Example |
|---|---|---|
| Nominal | Nothing. | |
| Task | Movement only. | A detector by the barn fired. The applet starts a chain and nothing is visible. |
| Warning | A person, seen once. | A person on the yard camera. |
| Error | A person and other evidence. | Movement by the barn, movement at the side gate, then a person on the yard camera. |
| Critical | An Error nobody has acknowledged. | |

- **The kind of evidence sets how far a chain can go** (decided). A chain with no person in
  it never passes Task, however long it lasts and however many detectors fire.
- **A level left standing climbs one rung at a time** (decided), each rung timed from
  reaching it, as in Sensor Watch. A person still being seen after the time set moves from
  Warning to Error. The times are configured (not known: their defaults).
- **What makes an Error is not final** (proposed: a person on a camera that counts, plus
  at least one other input). It is to be judged against real chains from the silent run.
- Kept beside the level shown is the level the evidence alone gives, as Sensor Watch keeps
  `real` beside an escalated level (proposed), so a message can say "a warning for six
  minutes".
- Escalation is worked out from when the level began, so a restart does not reset it
  (proposed).

A worse level counts at once. Sensor Watch's hold-off is not used here, because the actions
of a level (a light coming on) cannot wait a minute.

## How an incident ends

- **It is explained** (above).
- **The evidence stops.** An incident is a lease: each new piece of evidence renews it, and
  with none for the time set it ends by itself and is kept in the log with its chain
  (proposed; not known: the time).
- **Someone acknowledges it.**

An Error or a Critical ends only when it is acknowledged (proposed). It should not fade
because the person stood still or left: it stays on record as unacknowledged until a member
of the household has seen it.

## What each level can do

Each level has its own list, configured by the household. Every change of level goes to all
of them together, so the card, the event and the phone never disagree.

- **An event and device triggers,** as Sensor Watch has, carrying the level, the level the
  evidence gives, since when, and the chain as text and as a list (proposed; the names are
  not chosen).
- **Entities:** the current level and the open incident, so a dashboard can show them and
  Sensor Watch can watch them (proposed).
- **Actions:** anything Home Assistant can call. An Error might switch on every outside
  light and every light in the house; here that is only an action list.
- **Phone notifications** by level, with the phone's own urgency as Sensor Watch's
  blueprint sets it, so a Critical gets through silent mode.
- **Texts through [Phone and SMS](../applets/phone-and-sms.md)** (decided), for a Critical.
  - They go to the household always, and to **key holders** only when the house is empty.
  - A key holder is a person in [People](../applets/people.md) with a new permission,
    recorded with the date they agreed to it (proposed). Nobody is texted who has not
    agreed.
  - A text is one message of up to 160 characters and cannot carry a picture, so it is the
    chain in words: "Home 02:15. Person in the yard after movement by the barn. Nobody has
    answered. Reply OK if you are dealing with it."
  - **A reply of OK from any key holder acknowledges the incident** and stops the
    escalation, and everyone who was texted is told who has taken it (decided). Why: when
    several people are told and none of them knows who is dealing with it, each assumes
    another is, or all of them turn out.
- **Ringing a phone** is wanted (decided) and cannot be done yet: the FONA sketch does not
  dial out (BACKLOG, "FONA voice calls into the voice assistant"). A call that rings and
  hangs up would be enough to wake someone, and is far less than a voice call (proposed).

## Looking at an incident

The Camera Commander's clips dialog already plays an incident's clips in time order, with
Play all. The chain shown there gains the evidence that has no clip (a detector, a gate),
as chips in their place in the order (proposed). A notification can then point at the
incident, and the pictures a text cannot carry are one press away.

## A silent run first

Before any level does anything (proposed):

1. The applet logs each incident, its chain, the level it reached and what it would have
   done, and does nothing else.
2. The owner reads some weeks of real nights, and the rule for an Error and the times are
   set from them.
3. Levels are switched on one at a time, the lowest first.

## What stands in the way

- **Incoming texts can be lost** by the FONA sketch as it is (BACKLOG, "FONA Arduino
  firmware into the repo"). A lost "OK" leaves the ladder climbing, so that is fixed before
  replies are relied on.
- **The FONA cannot dial out** (above).
- **With Home Assistant down, nobody is told anything.** That is true of every
  notification today. Not designed.
- **The evidence log covers only the time Home Assistant has been running,** as the
  Commander's does.

## Rules for whoever builds it

- **General purpose.** No entity, camera, room or person is named in the code. The alarm
  panel applet fixed its entity names and its page says that has to be undone; don't repeat
  it.
- **Push, never poll** (RULE FOUR). Evidence arrives as Home Assistant pushes state
  changes. A lease or an escalation coming due is time-based work with one deadline each,
  as Sensor Watch's Stale has; nothing goes round the inputs on a timer.
- **Safe by construction** (RULE FIVE). An incident is a lease that ends by itself. An
  input, the FONA and the notification path each have a visible age.
- **Nothing fails silently.** A text that was queued and not sent, a reply that matched no
  incident and an action that failed are each said on the page and in the log.
- **Where it runs.** It works on Home Assistant's own state and events and must go on while
  the app restarts, so it belongs in the integration beside the Commander's incident log
  (proposed; see `docs/architecture.md`).
- **No real data** in code, tests, fixtures or the changelog: invented places, people and
  numbers only.
- The usual: RULE ZERO, tokensave for exploring, files under the limit, British English.

## Open, for the owner

- The rule for an Error, and whether a chain that moves towards the house should count for
  more than one that stays in one place.
- The times: how long an incident lasts with no new evidence, and how long each level
  stands before it climbs.
- What a Critical does when the household is in, beyond repeating to their phones.
- Whether there can be more than one incident at a time (two people in two places).
- How an expected visitor is told to the house: a snooze as Sensor Watch has, a calendar,
  or the gates alone. Sensor Watch does not allow a Critical to be snoozed; whether that
  holds here.
- Whether the ladder is shared code with Sensor Watch or only shares its names.
- The name of the key holder permission, and what a key holder is shown when they agree.
- The page: where the inputs, levels and action lists are configured.
