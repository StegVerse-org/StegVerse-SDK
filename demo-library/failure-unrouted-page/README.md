# Failure specimen F-38 — the page that stands but does not route

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-38,
*The Page That Stands but Does Not Route*
(steglearn.stegverse.org/failure-unrouted-page).

The specimen of record is StegLearn chain entry 58:
"Correction: the diathesis, assistant demo, and data track
routes restored." Three sections of the StegLearn face lost
their routes from the face's route table while their page
files stood on disk, complete; every reader who followed the
catalog's links to them received the face's not-found answer.
The loss and the restoration are both receipted on the
face's own chain.

This directory carries the experiment in miniature:

- `face.py` — a face in three parts: a page set (slug →
  content), a route table (slug → page file), and a catalog.
  `serve()` answers a reader's request, (200, content) or
  (404, None). `walk_catalog()` is the detection: it asks
  the face for every catalog slug and returns those that
  answer 404 while their page file exists. `restore_routes()`
  is the remediation: the missing routes are entered again,
  pointing at the page files that stood there all along.
- `test_face.py` — the proof suite: with two routes dropped,
  the walk flags exactly those two; the flagged slugs' page
  files exist (the failure is routing, not content); after
  restoration every catalog section serves 200 and no page
  file has been touched; a slug with neither file nor route
  is reported as absent, not unrouted, and a dangling route
  is absence too.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen
is the catalog, the route table, and the page set, in
miniature.
