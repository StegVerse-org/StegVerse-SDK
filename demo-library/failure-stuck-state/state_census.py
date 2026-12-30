"""Failure specimen F-05: the state nobody advances.

A paid crossing on the Base endpoint chain is recorded in legs: the
evaluation pair is written with its settlement PENDING, a settlement
pair records the broadcast as SUBMITTED, and a further pair records
the outcome once the on-chain receipt is read. For a time no leg read
receipts, and twenty crossings stood SUBMITTED for days.

RECORDS is the public record: every settlement-bearing entry of every
crossing that was ever SUBMITTED, copied from StegVerse-Labs/Site
chain8374/projection/export.ndjson as (chain entry, pair, the crossing
it belongs to, settlement status, time written).

The idle check below is a model. The failure register states that the
endpoint's idle check counted SUBMITTED as settled; that check is not
on the public chain, so idle_check_as_failed reproduces the stated
behaviour and is not a copy of the endpoint's code.
"""
import datetime as dt

RECORDS = (
    (113, "PAIR-000057", "PAIR-000057", "PENDING", "2026-11-19T19:10:28.936905+00:00"),
    (115, "PAIR-000058", "PAIR-000057", "SUBMITTED", "2026-11-19T19:16:38.477686+00:00"),
    (1589, "PAIR-000660", "PAIR-000057", "SETTLED", "2026-12-23T17:28:57.259903+00:00"),
    (147, "PAIR-000074", "PAIR-000074", "PENDING", "2026-12-06T13:38:02.075124+00:00"),
    (149, "PAIR-000075", "PAIR-000074", "SUBMITTED", "2026-12-06T13:38:10.367608+00:00"),
    (1621, "PAIR-000676", "PAIR-000074", "SETTLED", "2026-12-23T17:29:57.592057+00:00"),
    (527, "PAIR-000164", "PAIR-000164", "PENDING", "2026-12-10T14:31:15.506244+00:00"),
    (529, "PAIR-000165", "PAIR-000164", "SUBMITTED", "2026-12-10T14:32:12.663537+00:00"),
    (1591, "PAIR-000661", "PAIR-000164", "SETTLED", "2026-12-23T17:28:59.009902+00:00"),
    (535, "PAIR-000168", "PAIR-000168", "PENDING", "2026-12-10T14:33:20.143117+00:00"),
    (537, "PAIR-000169", "PAIR-000168", "SUBMITTED", "2026-12-10T14:33:26.155918+00:00"),
    (1593, "PAIR-000662", "PAIR-000168", "SETTLED", "2026-12-23T17:28:59.735692+00:00"),
    (563, "PAIR-000182", "PAIR-000182", "PENDING", "2026-12-10T14:40:20.294688+00:00"),
    (565, "PAIR-000183", "PAIR-000182", "SUBMITTED", "2026-12-10T14:40:29.144477+00:00"),
    (1623, "PAIR-000677", "PAIR-000182", "SETTLED", "2026-12-23T17:29:58.307793+00:00"),
    (799, "PAIR-000266", "PAIR-000266", "PENDING", "2026-12-12T12:46:51.445468+00:00"),
    (801, "PAIR-000267", "PAIR-000266", "SUBMITTED", "2026-12-12T12:46:57.497777+00:00"),
    (1595, "PAIR-000663", "PAIR-000266", "SETTLED", "2026-12-23T17:29:01.802306+00:00"),
    (803, "PAIR-000268", "PAIR-000268", "PENDING", "2026-12-12T12:47:52.655474+00:00"),
    (805, "PAIR-000269", "PAIR-000268", "SUBMITTED", "2026-12-12T12:47:58.575972+00:00"),
    (1597, "PAIR-000664", "PAIR-000268", "SETTLED", "2026-12-23T17:29:02.280564+00:00"),
    (807, "PAIR-000270", "PAIR-000270", "PENDING", "2026-12-12T12:48:52.608370+00:00"),
    (809, "PAIR-000271", "PAIR-000270", "SUBMITTED", "2026-12-12T12:48:58.383044+00:00"),
    (1599, "PAIR-000665", "PAIR-000270", "SETTLED", "2026-12-23T17:29:03.140353+00:00"),
    (819, "PAIR-000276", "PAIR-000276", "PENDING", "2026-12-12T12:51:52.860172+00:00"),
    (821, "PAIR-000277", "PAIR-000276", "SUBMITTED", "2026-12-12T12:51:58.793590+00:00"),
    (1601, "PAIR-000666", "PAIR-000276", "SETTLED", "2026-12-23T17:29:03.924467+00:00"),
    (827, "PAIR-000280", "PAIR-000280", "PENDING", "2026-12-12T12:53:53.177909+00:00"),
    (829, "PAIR-000281", "PAIR-000280", "SUBMITTED", "2026-12-12T12:53:58.891164+00:00"),
    (1603, "PAIR-000667", "PAIR-000280", "SETTLED", "2026-12-23T17:29:04.643629+00:00"),
    (839, "PAIR-000286", "PAIR-000286", "PENDING", "2026-12-13T13:07:12.308418+00:00"),
    (841, "PAIR-000287", "PAIR-000286", "SUBMITTED", "2026-12-13T13:07:17.757204+00:00"),
    (1605, "PAIR-000668", "PAIR-000286", "SETTLED", "2026-12-23T17:29:05.101474+00:00"),
    (851, "PAIR-000292", "PAIR-000292", "PENDING", "2026-12-13T13:10:15.113576+00:00"),
    (853, "PAIR-000293", "PAIR-000292", "SUBMITTED", "2026-12-13T13:10:20.808233+00:00"),
    (1607, "PAIR-000669", "PAIR-000292", "SETTLED", "2026-12-23T17:29:05.862319+00:00"),
    (859, "PAIR-000296", "PAIR-000296", "PENDING", "2026-12-13T13:12:13.774044+00:00"),
    (861, "PAIR-000297", "PAIR-000296", "SUBMITTED", "2026-12-13T13:12:20.117597+00:00"),
    (1609, "PAIR-000670", "PAIR-000296", "SETTLED", "2026-12-23T17:29:06.798701+00:00"),
    (891, "PAIR-000311", "PAIR-000311", "PENDING", "2026-12-14T02:22:50.695276+00:00"),
    (893, "PAIR-000312", "PAIR-000311", "SUBMITTED", "2026-12-14T02:23:00.619860+00:00"),
    (1611, "PAIR-000671", "PAIR-000311", "SETTLED", "2026-12-23T17:29:07.722974+00:00"),
    (907, "PAIR-000319", "PAIR-000319", "PENDING", "2026-12-15T02:47:33.798920+00:00"),
    (909, "PAIR-000320", "PAIR-000319", "SUBMITTED", "2026-12-15T02:47:39.233489+00:00"),
    (1613, "PAIR-000672", "PAIR-000319", "SETTLED", "2026-12-23T17:29:08.661636+00:00"),
    (1013, "PAIR-000372", "PAIR-000372", "PENDING", "2026-12-15T08:56:18.610345+00:00"),
    (1015, "PAIR-000373", "PAIR-000372", "SUBMITTED", "2026-12-15T08:56:25.256458+00:00"),
    (1625, "PAIR-000678", "PAIR-000372", "SETTLED", "2026-12-23T17:29:59.059348+00:00"),
    (1031, "PAIR-000381", "PAIR-000381", "PENDING", "2026-12-15T09:13:18.744149+00:00"),
    (1033, "PAIR-000382", "PAIR-000381", "SUBMITTED", "2026-12-15T09:13:24.854733+00:00"),
    (1615, "PAIR-000673", "PAIR-000381", "SETTLED", "2026-12-23T17:29:10.585106+00:00"),
    (1357, "PAIR-000544", "PAIR-000544", "PENDING", "2026-12-16T00:41:27.710704+00:00"),
    (1359, "PAIR-000545", "PAIR-000544", "SUBMITTED", "2026-12-16T00:41:33.228818+00:00"),
    (1617, "PAIR-000674", "PAIR-000544", "SETTLED", "2026-12-23T17:29:11.121587+00:00"),
    (1525, "PAIR-000628", "PAIR-000628", "PENDING", "2026-12-17T02:24:59.460522+00:00"),
    (1527, "PAIR-000629", "PAIR-000628", "SUBMITTED", "2026-12-17T02:25:06.618981+00:00"),
    (1627, "PAIR-000679", "PAIR-000628", "SETTLED", "2026-12-23T17:29:59.614857+00:00"),
    (1583, "PAIR-000657", "PAIR-000657", "PENDING", "2026-12-17T10:12:21.188003+00:00"),
    (1585, "PAIR-000658", "PAIR-000657", "SUBMITTED", "2026-12-17T10:12:29.057658+00:00"),
    (1619, "PAIR-000675", "PAIR-000657", "SETTLED", "2026-12-23T17:29:12.390445+00:00"),
    (1629, "PAIR-000680", "PAIR-000680", "PENDING", "2026-12-23T18:13:00.143344+00:00"),
    (1631, "PAIR-000681", "PAIR-000680", "SUBMITTED", "2026-12-23T18:13:06.188102+00:00"),
    (1633, "PAIR-000682", "PAIR-000680", "SETTLED", "2026-12-23T18:16:13.656339+00:00"),
    (1699, "PAIR-000715", "PAIR-000715", "PENDING", "2026-12-25T05:26:29.277435+00:00"),
    (1701, "PAIR-000716", "PAIR-000715", "SUBMITTED", "2026-12-25T05:26:34.815808+00:00"),
    (1703, "PAIR-000717", "PAIR-000715", "SETTLED", "2026-12-25T05:26:44.436969+00:00"),
)

CENSUS_AT = dt.datetime(2026, 12, 23, 17, 0, 0, tzinfo=dt.timezone.utc)
BOUND = dt.timedelta(hours=1)
PASSING_STATES = ("PENDING", "SUBMITTED")   # states meant to be left
TERMINAL_STATES = ("SETTLED", "FAILED_TERMINAL", "FAIL_CLOSED", "NOT_SUBMITTED")


class RecordEdited(Exception):
    """A leg tried to change an entry that was already written."""


def written(record):
    return dt.datetime.fromisoformat(record[4])


def standing(records, at):
    """The latest record of each crossing as of `at`."""
    latest = {}
    for record in sorted(records, key=written):
        if written(record) <= at:
            latest[record[2]] = record
    return latest


def census_by_presence(records, at):
    """How many crossings stand in each state. Says nothing of health."""
    counts = {}
    for record in standing(records, at).values():
        counts[record[3]] = counts.get(record[3], 0) + 1
    return counts


def census_by_age(records, at, bound=BOUND):
    """For each crossing standing in a passing state: its age and verdict."""
    out = {}
    for crossing, record in standing(records, at).items():
        if record[3] in PASSING_STATES:
            age = at - written(record)
            out[crossing] = (record[1], record[3], age, "STUCK" if age > bound else "IN FLIGHT")
    return out


def idle_check_as_failed(records, at):
    """The modelled failure: SUBMITTED is counted as settled."""
    return all(r[3] in TERMINAL_STATES + ("SUBMITTED",) for r in standing(records, at).values())


def idle_check(records, at):
    """Idle only when no crossing stands in a state meant to be left."""
    return all(r[3] in TERMINAL_STATES for r in standing(records, at).values())


def confirm(records, receipts, now, next_entry, next_pair):
    """The confirmer leg. For each crossing standing SUBMITTED whose
    receipt can be read, append a new record with the outcome. Entries
    already written are never changed. Returns the lengthened record.
    `receipts` maps a crossing to "SETTLED" or "FAILED_TERMINAL"; a
    crossing with no receipt yet is left standing."""
    before = tuple(records)
    out = list(records)
    for crossing, record in sorted(standing(records, now).items()):
        if record[3] != "SUBMITTED" or crossing not in receipts:
            continue
        if receipts[crossing] not in ("SETTLED", "FAILED_TERMINAL"):
            raise ValueError("a receipt settles or fails; got %r" % (receipts[crossing],))
        out.append((next_entry, "PAIR-%06d" % next_pair, crossing, receipts[crossing], now.isoformat()))
        next_entry += 2
        next_pair += 1
    if tuple(out[:len(before)]) != before:
        raise RecordEdited("the confirmer appends; it does not edit")
    return tuple(out)
