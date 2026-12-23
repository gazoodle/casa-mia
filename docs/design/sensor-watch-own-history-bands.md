# Sensor Watch: bands against a sensor's own history (the brief)

A numeric watch judges a reading against fixed bands. That works when every sensor of a
kind should read the same, and fails when each has its own normal. The owner asked for
this on 2026-12-11, after a power cut: the Wi-Fi devices were put in one group, and their
signals in ordinary running ran from −24 dBm to −87 dBm. Fixed bands kept the devices
that are always far from an access point in warning for ever, and said nothing about a
device beside an access point that had dropped 19 dB. Sorting the devices into range
classes by hand was considered and turned down: the list would need keeping.

Each point below is marked **agreed** (the owner said it) or **proposed** (an agent's
suggestion that he has not ruled on). Built in 2026.12.1-b15 (2026-12-23) as written
here, in both directions; `docs/handover/sensor-watch.md` says how, and `BACKLOG.md`
what is left.

## What it adds

- **A second set of bands, measured from the sensor's usual value** (agreed). A numeric
  record or profile may carry them beside its ordinary bands. A sensor that usually reads
  −33 and now reads −52 is 19 below its usual.
- **Worse only** (agreed, 2026-12-11). The bands say how far below its usual a reading
  may fall. A reading better than usual is nominal. Why: only worse matters for Wi-Fi,
  and after an access point is moved or its power changed, the devices that improved
  need no attention and learn their new usual by themselves. "Better than usual" can be
  added later.
- **The level is the worse of the two sets** (proposed). The ordinary bands still apply,
  so a profile can keep a floor such as "below −85: barely connected" whatever the
  sensor's usual is.
- **Which way is worse** (proposed). The record says whether lower or higher is worse.
  Wi-Fi signal is lower; a temperature in a freezer would be higher. The first version
  may build lower only if that is simpler, but the stored form must allow both.

## The usual value

- **What it is** (proposed; the owner took the recommendation, 2026-12-11): the mean of
  Home Assistant's long-term statistics for the sensor over the last 30 days, leaving
  out the most recent 24 hours. Why the gap: a fault in progress must not become the
  usual while it is being judged.
- **When it is worked out** (proposed): once a day, and when a watch with these bands is
  made or changed. It is stored (`kept.py`), so no reading causes a calculation (core:
  Optimise, do it once). A daily job is time-based work, not a poll (RULE FOUR).
- **It is a lease** (RULE FIVE). The stored value carries the date it was worked out.
  If the daily calculation fails, the old value stays in use and the row and the page
  say how old it is; the failure is logged with its reason.
- **Not enough history** (proposed): under 7 days of statistics, or a sensor with no
  long-term statistics at all (no `state_class`). The own-history bands then do not
  apply, the ordinary bands still do, and the row says the watch is learning, or that
  the sensor keeps no statistics.
- **A lasting change becomes the usual** (known, accepted for the first version). A
  sensor that drops and stays there stops being flagged as the 30 days fill with the new
  readings. The ordinary bands are the backstop for a value that is bad whatever its
  history.

## Defaults for the library's Wi-Fi profile

A new profile, "Wi-Fi signal (own history)" (proposed; figures the owner took as
recommended, 2026-12-11, to be tuned on the box):

| Reading | Level | Message |
|---|---|---|
| 6 dB or more below its usual | task | Wi-Fi weaker than usual |
| 10 dB or more below its usual | warning | Wi-Fi much weaker than usual |
| below −85 dBm (ordinary band) | error | Wi-Fi barely connected |

A level from these bands counts after 3 hours (agreed, 2026-12-23), through the hold-off a
record already has: a worse level must last, a better one counts at once. Why: the
devices report one sample an hour and about a third had a standard deviation of 3 dB or
more.
A week of their readings replayed gave 379 changes of level with the bands alone and 17
with the 3 hours. A width that follows each sensor's own spread, and a median of recent
readings, were both tried in the replay and did less; neither is to be built.

The existing fixed-band Wi-Fi profile stays as it is.

## Where it goes

- `levels.py`: the evaluator is given the usual value and returns the worse of the two
  sets. `accuracy` applies to the new edges as it does to the old.
- `records/`: the stored form of the new bands on a record and a profile (refused on
  save if malformed, as `_ladder` refuses bad bands), and the daily calculation through
  the statistics call `source.py` already has.
- `kept.py`: each sensor's usual value and its date.
- The page's band editor: a second ladder, "below its usual", and the usual value shown
  beside the reading. The gauge card's arc marks the usual value.
- `library.json` and the guide's table (`tools/library_table.py`).
- Tests beside `tests/test_sensor_watch_levels.py` with a controlled clock, and
  `tests_ha` because `integration/` changes.

## Order of building

1. The evaluator, the stored form and the daily calculation, with their tests. The
   bands can then be set through the API and seen working on the box.
2. The page's editor and the usual value on the row.
3. The gauge card, the library profile and the guide.

## Open

- Whether a group's page should list its members by distance from usual, which is what
  finding the devices to restart after a power cut needed.
- The first reading after a device restarts was seen to differ from the next hour's by
  several dB. The 3-hour hold-off should cover it; check on the box.
